"""Content language is a reader choice, never an account/UI restriction."""
import io
import re
from tempfile import TemporaryDirectory
from django.conf import settings
from django.http import HttpRequest
from django.test import TestCase,override_settings
from django.core.management import call_command
from django.contrib.auth import get_user_model
from accounts.models import Preferences
from accounts.services import bind_device

class UnifiedLibraryJourneyTests(TestCase):
 def setUp(self):
  self.media=TemporaryDirectory();self.addCleanup(self.media.cleanup)
  s=override_settings(LOCAL=True,MAISON_LOCAL_FIXTURES=True,MEDIA_STORAGE_BACKEND='local',MEDIA_ROOT=self.media.name);s.enable();self.addCleanup(s.disable)
  call_command('seed_local_pilot',stdout=io.StringIO())
 def sign_in(self,user):
  # force_login alone is signed out again by DeviceSessionMiddleware: the browser must hold the device cookie.
  self.client.force_login(user);request=HttpRequest();request.session=self.client.session
  bind_device(request,user);request.session.save()
  self.client.cookies[getattr(settings,'DEVICE_COOKIE_NAME','__Host-earnalism_device')]=request._maison_device_cookie
 def assert_rendered_for(self,response,user):
  body=re.search(r'<body\b[^>]*>',response.content.decode()).group(0)
  self.assertIn('data-member="true"',body);self.assertIn(f'data-member-id="{user.public_id}"',body)
 def test_old_bengali_links_preserve_content_filters_tokens_and_post_bodies(self):
  r=self.client.get('/bn/search/?content_locale=bn&q=river');self.assertEqual(r.status_code,302);self.assertEqual(r['Location'],'/en/search/?content_locale=bn&q=river');self.assertIn('no-store',r['Cache-Control'])
  r=self.client.post('/bn/verify-email/exact-token/',{'confirmation':'yes'});self.assertEqual(r.status_code,307);self.assertEqual(r['Location'],'/en/verify-email/exact-token/')
 def test_every_reader_sees_both_book_languages_unless_explicitly_filtered(self):
  u=get_user_model().objects.create_user('language-reader@example.test','Original-language-password-47',is_verified=True);Preferences.objects.create(user=u,locale='bn');self.sign_in(u)
  r=self.client.get('/en/explore/');self.assertEqual(r.status_code,200);self.assert_rendered_for(r,u);self.assertEqual({c['locale'] for c in r.context['cards']},{'en','bn'});self.assertContains(r,'All languages');self.assertContains(r,'data-ui-locale="en"');self.assertNotContains(r,'aria-label="Interface language"')
  for code in ['bn','en']:
   r=self.client.get('/en/explore/',{'content_locale':code});self.assertEqual(r.status_code,200);self.assertEqual({c['locale'] for c in r.context['cards']},{code})
  r=self.client.get('/en/');self.assert_rendered_for(r,u);self.assertEqual({c['locale'] for c in r.context['cards']},{'en','bn'})
 def test_old_bengali_signin_and_notices_use_same_english_journey(self):
  for route in ['sign-in','sign-up','privacy','terms','contact','settings','series']:
   r=self.client.get('/bn/'+route+'/',follow=True);self.assertEqual(r.status_code,200);self.assertEqual(r['Content-Language'],'en');self.assertContains(r,'data-ui-locale="en"');self.assertNotContains(r,'aria-label="Interface language"')

 def test_service_worker_precaches_only_the_shared_english_shell(self):
  response=self.client.get('/maison-sw.js');self.assertEqual(response.status_code,200)
  source=response.content.decode();self.assertIn('/en/offline/',source);self.assertNotIn('/bn/offline/',source)
