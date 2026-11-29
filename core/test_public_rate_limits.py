"""Contract public_read and search policies (openapi x-rate-policies) on API and SSR routes."""
import json
import uuid
from unittest.mock import patch
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import JsonResponse
from django.test import TestCase,RequestFactory,override_settings
from accounts.models import RateLimitBucket
from core.rate_limits import MemberRateLimitMiddleware,_operations,_policy


@override_settings(LOCAL=True,PUBLIC_BASE_URL='https://maison.example',ALLOWED_HOSTS=['maison.example','testserver'],MAISON_PUBLICATION_TERRITORIES=['IN'])
class PublicRateLimitTests(TestCase):
    def setUp(self):
        # One fixed instant inside a window, so a burst never straddles a minute boundary.
        clock=patch('accounts.services.time.time',return_value=1795000010.25);clock.start();self.addCleanup(clock.stop)

    def get(self,path,ip='192.0.2.10',**extra):
        return self.client.get(path,REMOTE_ADDR=ip,**extra)

    def sign_in(self,email):
        user=get_user_model().objects.create_user(email,'A-strong-local-password-47',is_verified=True)
        self.client.get('/en/sign-in/')
        data={'email':email,'password':'A-strong-local-password-47','return_to':'/en/vault/','password_purpose_consent':'on','password_purpose_version':'password-account-v1'}
        if settings.CSRF_COOKIE_NAME in self.client.cookies:data['csrfmiddlewaretoken']=self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.assertEqual(self.client.post('/en/sign-in/',data).status_code,302)
        self.assertEqual(self.client.get('/en/vault/').status_code,200)
        return user

    def exhaust(self,paths,limit,ip='192.0.2.10'):
        for n in range(limit):
            response=self.get(paths[n%len(paths)],ip)
            self.assertNotEqual(response.status_code,429,(n,paths[n%len(paths)]))
            self.assertNotEqual(response.status_code,503,(n,paths[n%len(paths)]))

    def assertLimited(self,response,limit):
        self.assertEqual(response.status_code,429,response.content[:200])
        self.assertEqual(response['RateLimit-Limit'],str(limit))
        self.assertEqual(response['RateLimit-Remaining'],'0')
        self.assertEqual(response['RateLimit-Reset'],'10')
        self.assertEqual(response['Retry-After'],response['RateLimit-Reset'])
        self.assertIn('no-store',response['Cache-Control'])

    def test_policies_come_from_the_contract(self):
        rules={(expression.pattern,method):(name,policy) for expression,method,name,policy in _operations()}
        self.assertEqual(rules[('^/api/v1/content/previews/[^/]+$','GET')],('public_read',{'requests':120,'window_seconds':60,'scope':'IP'}))
        self.assertEqual(rules[('^/api/v1/search$','GET')][0],'search')
        self.assertEqual(rules[('^/api/v1/search$','GET')][1]['requests'],30)
        self.assertEqual(rules[('^/api/v1/home$','GET')][0],'public_read')

    def test_preview_api_limited_per_ip(self):
        path='/api/v1/content/previews/'+str(uuid.uuid4())
        self.exhaust([path],120)
        self.assertLimited(self.get(path),120)
        self.assertEqual(json.loads(self.get(path).content)['code'],'rate_limited')
        # Another client network is unaffected.
        self.assertNotEqual(self.get(path,ip='192.0.2.11').status_code,429)

    def test_audio_preview_limited_per_ip(self):
        api='/api/v1/content/audio-previews/'+str(uuid.uuid4())
        page='/en/listen/'+str(uuid.uuid4())+'/preview/'
        # The SSR preview page and the API share one public_read budget.
        self.exhaust([api,page],120)
        self.assertLimited(self.get(api),120)
        denied=self.get(page)
        self.assertLimited(denied,120)
        self.assertTrue(denied['Content-Type'].startswith('text/html'))
        self.assertNotEqual(self.get(api,ip='192.0.2.11').status_code,429)

    def test_search_limited_per_ip_and_member(self):
        paths=['/api/v1/search?q=a','/api/v1/catalog?q=b','/en/search/?q=c','/en/explore/']
        self.exhaust(paths,30)
        for path in paths:self.assertLimited(self.get(path),30)
        self.assertTrue(self.get('/en/search/?q=d')['Content-Type'].startswith('text/html'))
        self.assertNotEqual(self.get('/api/v1/search?q=a',ip='192.0.2.11').status_code,429)
        # A signed-in member is keyed by member and IP, so a busy shared address
        # does not consume the member's budget, and the member is still bounded.
        self.sign_in('search-limit@example.test')
        self.exhaust(paths,30)
        self.assertLimited(self.get('/api/v1/search?q=a'),30)
        self.assertEqual(RateLimitBucket.objects.filter(purpose='api_search').count(),3)

    def test_anonymous_reader_page_limited(self):
        edition=str(uuid.uuid4());unit=str(uuid.uuid4())
        paths=['/en/read/'+edition+'/'+unit+'/','/en/read/'+edition+'/','/api/v1/content/previews/'+str(uuid.uuid4())]
        self.exhaust(paths,120)
        denied=self.get(paths[0])
        self.assertLimited(denied,120)
        self.assertTrue(denied['Content-Type'].startswith('text/html'))
        self.assertNotIn(b'"code"',denied.content)
        # Signed-in reader pages are not on the anonymous public_read budget.
        RateLimitBucket.objects.all().delete()
        self.sign_in('reader-limit@example.test')
        self.get(paths[0])
        self.assertFalse(RateLimitBucket.objects.filter(purpose='api_public_read').exists())

    def test_catalog_cache_headers_unchanged_under_limit(self):
        for path,limit in [('/api/v1/home?locale=en&territory=IN',120),('/api/v1/catalog?locale=en&territory=IN',30)]:
            response=self.client.get(path,HTTP_HOST='maison.example',secure=True,REMOTE_ADDR='192.0.2.20')
            self.assertEqual(response.status_code,200,response.content[:200])
            self.assertEqual(response['Cache-Control'],'public, max-age=0, must-revalidate')
            self.assertTrue(response['Cloudflare-CDN-Cache-Control'].startswith('public, max-age='))
            # Per-client counters never ride on a shared-cacheable response.
            for header in ('RateLimit-Limit','RateLimit-Remaining','RateLimit-Reset','Retry-After'):self.assertNotIn(header,response)
        self.assertEqual(RateLimitBucket.objects.filter(purpose__in=['api_public_read','api_search']).count(),2)

    def test_non_get_and_unlisted_pages_have_no_public_policy(self):
        factory=RequestFactory()
        for method,path in [('post','/en/search/'),('get','/en/titles/x/'),('get','/en/read/'),('get','/api/v1/catalog/extra')]:
            request=getattr(factory,method)(path);request.user=AnonymousUser()
            self.assertEqual(_policy(request),(None,None),(method,path))


class PublicClientContextTests(TestCase):
    def setUp(self):
        self.factory=RequestFactory();self.called=0
        def downstream(request):self.called+=1;return JsonResponse({'ok':True})
        self.middleware=MemberRateLimitMiddleware(downstream)

    @override_settings(LOCAL=False)
    def test_missing_trusted_ip_is_unavailable_not_unlimited(self):
        for path,html in [('/api/v1/content/previews/'+str(uuid.uuid4()),False),('/api/v1/search',False),('/en/search/',True),('/en/read/'+str(uuid.uuid4())+'/',True)]:
            request=self.factory.get(path,REMOTE_ADDR='127.0.0.1',HTTP_CF_CONNECTING_IP='203.0.113.1')
            request.user=AnonymousUser();request.session={};request.trusted_client_ip=None;request.request_id=str(uuid.uuid4())
            response=self.middleware(request)
            self.assertEqual(response.status_code,503,path)
            self.assertIn('Retry-After',response)
            if html:self.assertTrue(response['Content-Type'].startswith('text/html'),path)
            else:self.assertEqual(json.loads(response.content)['code'],'client_context_unavailable')
        self.assertEqual(self.called,0)
        self.assertFalse(RateLimitBucket.objects.exists())

    @override_settings(LOCAL=False)
    def test_trusted_ip_is_the_identity(self):
        request=self.factory.get('/api/v1/search',REMOTE_ADDR='127.0.0.1')
        request.user=AnonymousUser();request.session={};request.trusted_client_ip='2001:db8::5'
        self.assertEqual(self.middleware(request)['RateLimit-Limit'],'30')
        self.assertEqual(self.called,1)
