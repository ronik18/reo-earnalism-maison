"""Query budget and old-vs-new equality for GET /api/v1/home (shelves batched into one catalog query)."""
import json
import uuid
from copy import copy
from datetime import timedelta
from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.test import RequestFactory,TestCase,override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from library import services as svc,views
from library.collection_models import CatalogCollection,CatalogItem
from library.models import Work,Edition,Revision,Unit,Asset,Rights


def legacy_home(request):
    """Verbatim copy of the pre-optimisation view body (one collection_detail per shelf)."""
    from library.collections import collection_summary,collection_detail
    locale,territory=views.context(request);cards=svc.catalog_cards(locale,territory,limit=1)
    shelves=[]
    for collection in CatalogCollection.objects.filter(published=True).order_by('slug','id')[:6]:
        shelf_request=copy(request);shelf_request.GET=request.GET.copy();shelf_request.GET.pop('cursor',None);shelf_request.GET['limit']='12'
        shelf_cards=collection_detail(shelf_request,collection.id,locale,territory)['items']
        shelves.append({'collection':collection_summary(collection,locale,territory,cards=shelf_cards),'items':shelf_cards})
    data={'locale':locale,'territory':territory,'hero':cards[0] if cards else None,'shelves':shelves,
          'catalog_version':svc.digest(svc.canonical_bytes(cards))}
    return data,views._catalog_ttl([*cards,*[card for shelf in shelves for card in shelf['items']]],territory)


def live_edition(n,locale='en',rights=True,cover=True):
    work=Work.objects.create(slug=f'perf-{n}-{locale}',title=f'Perf title {n:03d}',creators=[{'name':'Perf Author','role':'author'}] if False else [])
    e=Edition.objects.create(work=work,slug=f'perf-{n}-{locale}',locale=locale)
    r=Revision.objects.create(edition=e,title=work.title,access_policy={'reader':'free' if n%2 else 'paid'})
    unit=Unit.objects.create(revision=r,title='U',ordinal=1)
    Asset.objects.create(revision=r,unit=unit,kind='reader_package',state='ready',storage_key=f'revisions/{r.id}/{uuid.uuid4()}.json',sha256='0'*64,bytes=1,content_type='application/json')
    if cover:Asset.objects.create(revision=r,kind='cover',state='ready',storage_key=f'revisions/{r.id}/{uuid.uuid4()}.jpg',sha256=f'{n:064x}',bytes=1,content_type='image/jpeg')
    if rights:Rights.objects.create(revision=r,format='reader',action='read',territories=['IN'],starts_at=timezone.now()-timedelta(days=1),
        ends_at=timezone.now()+timedelta(days=1+n%5),approved=True,test_only=True,evidence='perf fixture')
    r.state='live';r.save();e.live_revision=r;e.save()
    return e


@override_settings(PUBLIC_BASE_URL='https://maison.example',ALLOWED_HOSTS=['maison.example'],MAISON_PUBLICATION_TERRITORIES=['IN'],LOCAL=True)
class HomeBatchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.editions=[live_edition(i) for i in range(40)]
        cls.editions+= [live_edition(100+i,'bn') for i in range(5)]
        cls.dead=[live_edition(200+i,rights=False) for i in range(3)]
        for c in range(7):
            col=CatalogCollection.objects.create(slug=f'shelf-{c}',title_en=f'Shelf {c}',title_bn=f'S{c}',published=c!=3,kind='shelf')
            members=[cls.editions[(c*5+k)%45] for k in range(16 if c==0 else 6)]
            if c==1:members.insert(2,cls.dead[0]);members.insert(5,cls.dead[1])
            for order,e in enumerate(dict.fromkeys(members)):CatalogItem.objects.create(collection=col,edition=e,sort_order=order*3)
        CatalogCollection.objects.create(slug='empty-shelf',title_en='Empty',title_bn='E',published=True)

    def request(self,query=''):
        request=RequestFactory().get('/api/v1/home'+query,HTTP_HOST='maison.example',secure=True)
        request.user=AnonymousUser();request.territory='IN'
        return request

    def test_same_json_and_ttl_as_per_shelf_implementation(self):
        for query in ('?locale=en&territory=IN','?territory=IN','?locale=bn&territory=IN','?locale=en&territory=IN&cursor=junk'):
            with self.subTest(query=query):
                expected,ttl=legacy_home(self.request(query))
                response=views.home(self.request(query));self.assertEqual(response.status_code,200)
                self.assertEqual(json.loads(response.content),json.loads(json.dumps(expected)))
                self.assertEqual(int(response['Cache-Control'].split('s-maxage=')[1].split(',')[0]),ttl)
        data=json.loads(views.home(self.request('?locale=en&territory=IN')).content)
        self.assertEqual(len(data['shelves']),6);self.assertLessEqual(max(len(s['items']) for s in data['shelves']),12)
        self.assertEqual(max(len(s['items']) for s in data['shelves']),12)  # truncated from 16
        titles={x['title'] for s in data['shelves'] for x in s['items']};self.assertNotIn(self.dead[0].live_revision.title,titles)

    def test_query_budget_before_and_after(self):
        request=self.request('?locale=en&territory=IN')
        with CaptureQueriesContext(connection) as old:legacy_home(request)
        with CaptureQueriesContext(connection) as new:views.home(request)
        print(f'\nHOME view queries: before={len(old)} after={len(new)}')
        self.assertGreater(len(old),20)
        self.assertLessEqual(len(new),10)
        # constant in the number of shelves
        self.assertLessEqual(len(new),len(old)//3)
