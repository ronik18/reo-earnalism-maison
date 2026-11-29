"""Razorpay server adapter. No SDK retry of ambiguous financial mutations."""
import base64
import hashlib
import http.client  # noqa: F401 - tests patch billing.razorpay.http.client.HTTPSConnection (the shared module object)
import json
import re
from urllib.parse import urlencode
from django.conf import settings
from core.api import DomainError
from . import provider_http


def enabled():return bool(getattr(settings,'RAZORPAY_ENABLED',False))


def configuration():
    mode=getattr(settings,'RAZORPAY_MODE','test');key=getattr(settings,'RAZORPAY_KEY_ID','');secret=getattr(settings,'RAZORPAY_KEY_SECRET','')
    if (not enabled() or mode not in {'test','live'} or not key.startswith('rzp_'+mode+'_') or not secret
        or not getattr(settings,'MERCHANT_ENTITY_CONFIG_VERSION','')):
        raise DomainError('provider_not_enabled','Merchant configuration is incomplete.',503)
    if mode=='live' and not getattr(settings,'RAZORPAY_LIVE_APPROVED',False):
        raise DomainError('provider_not_enabled','Live merchant activation is not approved.',503)
    return mode,key,secret


def provider_id(value,prefix):
    if not isinstance(value,str) or not re.fullmatch(re.escape(prefix)+r'_[A-Za-z0-9]{1,110}',value):
        raise DomainError('invalid_provider_identity','Provider identity is invalid.',422)
    return value


class RazorpayClient:
    def __init__(self):self.mode,self.key_id,self.secret=configuration()
    def request(self,method,path,payload=None):
        if not isinstance(path,str) or not path.startswith('/'):raise DomainError('invalid_provider_request','Invalid provider operation.',422)
        headers={'Authorization':'Basic '+base64.b64encode((self.key_id+':'+self.secret).encode()).decode(),'Accept':'application/json','Content-Type':'application/json'}
        return provider_http.request_json('api.razorpay.com',method,'/v1'+path,payload,headers)
    def create_order(self,order):
        return self.request('POST','/orders',{'amount':order.total_minor,'currency':order.currency,'receipt':str(order.id),
            'partial_payment':False,'notes':{'maison_order_id':str(order.id),'merchant_config':order.offer_snapshot['merchant_config']}})
    def find_order(self,order):
        # Receipt is not assumed to be a provider-global idempotency guarantee.
        # Only complete bounded search results may supply a matching provider order; absence never retries POST.
        params={'count':100,'from':max(0,int(order.created_at.timestamp())-60)}
        found=[]
        for skip in range(0,500,100):
            data=self.request('GET','/orders?'+urlencode({**params,'skip':skip}));items=data.get('items')
            if not isinstance(items,list):raise DomainError('provider_response_invalid','Merchant order collection is invalid.',503)
            found.extend(row for row in items if row.get('receipt')==str(order.id) and isinstance(row.get('notes'),dict) and row['notes'].get('maison_order_id')==str(order.id))
            if len(items)<100:break
        else:raise DomainError('provider_search_incomplete','Merchant search exceeded its safe bound; reconciliation requires review.',503)
        if len(found)>1:raise DomainError('provider_identity_ambiguous','Multiple merchant orders require review.',409)
        return found[0] if found else None
    def delete_customer_token(self,customer_id,token_id):return self.request('DELETE','/customers/'+provider_id(customer_id,'cust')+'/tokens/'+provider_id(token_id,'token'))
    def fetch_customer_token(self,customer_id,token_id):return self.request('GET','/customers/'+provider_id(customer_id,'cust')+'/tokens/'+provider_id(token_id,'token'))
    def cancel_customer_token(self,customer_id,token_id):return self.request('PUT','/customers/'+provider_id(customer_id,'cust')+'/tokens/'+provider_id(token_id,'token')+'/cancel',{})
    def fetch_invoice(self,invoice_id):return self.request('GET','/invoices/'+provider_id(invoice_id,'inv'))
    def fetch_subscription(self,subscription_id):return self.request('GET','/subscriptions/'+provider_id(subscription_id,'sub'))
    def cancel_subscription(self,subscription_id):return self.request('POST','/subscriptions/'+provider_id(subscription_id,'sub')+'/cancel',{'cancel_at_cycle_end':True})
    def fetch_payment(self,payment_id):return self.request('GET','/payments/'+provider_id(payment_id,'pay'))
    def order_payments(self,order_id):return self.request('GET','/orders/'+provider_id(order_id,'order')+'/payments')
    def create_refund(self,refund):
        return self.request('POST','/payments/'+provider_id(refund.payment.provider_payment_id,'pay')+'/refund',{
            'amount':refund.amount_minor,'speed':'normal','receipt':str(refund.id),'notes':{'maison_refund_id':str(refund.id)}})
    def fetch_refund(self,refund_id):return self.request('GET','/refunds/'+provider_id(refund_id,'rfnd'))
    def find_refund(self,refund):
        payment=provider_id(refund.payment.provider_payment_id,'pay');found=[]
        for skip in range(0,500,100):
            data=self.request('GET',f'/payments/{payment}/refunds?'+urlencode({'count':100,'skip':skip}));items=data.get('items')
            if not isinstance(items,list):raise DomainError('provider_response_invalid','Merchant refund collection is invalid.',503)
            found.extend(row for row in items if row.get('receipt')==str(refund.id) and isinstance(row.get('notes'),dict) and row['notes'].get('maison_refund_id')==str(refund.id))
            if len(items)<100:break
        else:raise DomainError('provider_search_incomplete','Merchant search exceeded its safe bound; reconciliation requires review.',503)
        if len(found)>1:raise DomainError('provider_identity_ambiguous','Multiple merchant refunds require review.',409)
        return found[0] if found else None


def evidence_hash(data):return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
