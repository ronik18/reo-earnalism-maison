"""Query budget and old-vs-new equality for GET /commerce/orders/<id> and GET /commerce/orders."""
import json
import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.models import Sum,Q
from django.test import RequestFactory,TestCase,override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from . import views
from .models import Offer,Order,Payment,Refund,Entitlement
from .services import checkout_data
from .testing import declare_residence


def legacy_order_data(row):
    """Verbatim pre-optimisation order_data (separate refund-sum, latest-payment and entitlement queries)."""
    refunded=row.payments.aggregate(n=Sum('refunds__amount_minor',filter=Q(refunds__status='processed')))['n'] or 0
    payment=row.payments.order_by('-captured_at').first()
    return {'order_id':str(row.id),'offer_id':str(row.offer_id),'offer_version':row.offer_snapshot.get('offer_version',row.offer.version),'status':row.status,'fulfillment_status':row.fulfillment_status,
        'amount':{'amount_minor':row.total_minor,'currency':row.currency},'refunded_amount_minor':refunded,'payment_status':payment.status if payment else 'not_started',
        'created_at':row.created_at.isoformat().replace('+00:00','Z'),'expires_at':row.expires_at.isoformat().replace('+00:00','Z'),'version':row.version,'checkout':checkout_data(row),'entitlement_ids':[str(x) for x in row.entitlements.values_list('id',flat=True)],'return_path':row.return_path}


@override_settings(LOCAL=True,MAISON_LOCAL_FIXTURES=True)
class OrderQueryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user=get_user_model().objects.create_user('perf-payer@example.test','Local-Perf-Payment-47',is_verified=True)
        cls.other=get_user_model().objects.create_user('perf-other@example.test','Local-Perf-Payment-48',is_verified=True)
        declare_residence(cls.user,'IN')
        cls.offer=Offer.objects.create(code='perf-pass',name='Perf pass',kind='one_time_pass',formats=['reader'],price_minor=100,currency='INR',duration_seconds=86400,terms_version='t')
        now=timezone.now();cls.orders=[]
        for i in range(8):
            live=i%2==0
            order=Order.objects.create(user=cls.user,offer=cls.offer,total_minor=100+i,currency='INR',market='IN',provider='razorpay',offer_snapshot={'territory':'IN'},operation_id=uuid.uuid4(),request_sha256='a'*64,
                provider_order_id=f'order_perf{i}' if live else None,status='created' if live else 'paid',paid_at=None if live else now,expires_at=now+timedelta(hours=1))
            cls.orders.append(order)
            if not live:
                p=Payment.objects.create(order=order,provider='local_test',provider_payment_id=f'pay{i}',amount_minor=order.total_minor,currency='INR',captured_at=now-timedelta(minutes=i),verification_source='synthetic_test',evidence_sha256='b'*64)
                Payment.objects.create(order=order,provider='local_test',provider_payment_id=f'pay{i}b',amount_minor=1,currency='INR',captured_at=now-timedelta(hours=1),status='authorized',verification_source='synthetic_test',evidence_sha256='b'*64)
                if i%3==0:Refund.objects.create(payment=p,operation_id=uuid.uuid4(),proposed_amount_minor=10,amount_minor=10,currency='INR',reason='x',status='processed',approved_by=cls.other,approved_at=now,processed_at=now,provider_refund_id=f'rfnd_perf{i}')
                Refund.objects.create(payment=p,operation_id=uuid.uuid4(),proposed_amount_minor=5,currency='INR',reason='x',status='requested')
        Order.objects.create(user=cls.other,offer=cls.offer,total_minor=5,currency='INR',market='IN',offer_snapshot={},operation_id=uuid.uuid4(),request_sha256='a'*64,expires_at=now+timedelta(hours=1))

    def request(self,path):
        request=RequestFactory().get(path);request.user=self.user;request.territory='IN';return request

    def call(self,view,path,*args):
        response=view(self.request(path),*args);return response

    def test_single_order_same_json_and_etag(self):
        for order in self.orders:
            fresh=Order.objects.select_related('offer','user').get(pk=order.pk)
            response=self.call(views.order,f'/api/v1/commerce/orders/{order.id}',order.id)
            self.assertEqual(response.status_code,200);self.assertEqual(response['ETag'],f'"v{order.version}"')
            self.assertEqual(json.loads(response.content),json.loads(json.dumps(legacy_order_data(fresh))))
        self.assertEqual(self.call(views.order,'/x',uuid.uuid4()).status_code,404)

    def test_other_members_order_still_404(self):
        foreign=Order.objects.get(user=self.other)
        self.assertEqual(self.call(views.order,'/x',foreign.id).status_code,404)

    def test_order_list_same_json_and_pagination(self):
        response=self.call(views.orders,'/api/v1/commerce/orders?limit=5');body=json.loads(response.content)
        legacy=[legacy_order_data(o) for o in Order.objects.filter(user=self.user).select_related('offer').order_by('-created_at','-id')[:5]]
        self.assertEqual(body['items'],json.loads(json.dumps(legacy)));self.assertTrue(body['has_more'])
        page2=json.loads(self.call(views.orders,'/api/v1/commerce/orders?limit=5&cursor='+body['next_cursor']).content)
        self.assertEqual(len(page2['items']),3)
        self.assertEqual({x['order_id'] for x in body['items']+page2['items']},{str(o.id) for o in self.orders})

    def test_query_budgets_before_and_after(self):
        order=self.orders[0]  # live checkout: also reads the declared residence
        with CaptureQueriesContext(connection) as old:
            row=Order.objects.filter(pk=order.pk,user=self.user).select_related('offer').first();legacy_order_data(row)
        with CaptureQueriesContext(connection) as new:self.call(views.order,'/x',order.id)
        print(f'\nORDER GET view queries: before={len(old)} after={len(new)}')
        self.assertLessEqual(len(new),2);self.assertLess(len(new),len(old))
        with CaptureQueriesContext(connection) as old_list:
            for row in Order.objects.filter(user=self.user).select_related('offer').order_by('-created_at','-id')[:8]:legacy_order_data(row)
        with CaptureQueriesContext(connection) as new_list:self.call(views.orders,'/api/v1/commerce/orders?limit=8')
        print(f'ORDER LIST (8 rows) view queries: before={len(old_list)+1} after={len(new_list)}')
        self.assertLessEqual(len(new_list),3)

    def test_list_queries_do_not_grow_with_rows(self):
        with CaptureQueriesContext(connection) as few:self.call(views.orders,'/api/v1/commerce/orders?limit=2')
        with CaptureQueriesContext(connection) as many:self.call(views.orders,'/api/v1/commerce/orders?limit=8')
        self.assertEqual(len(few),len(many))
