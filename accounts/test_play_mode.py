from django.db import IntegrityError,connection,transaction
from django.test import TestCase,Client
from library.validation import validate_schema
from .models import User,Preferences

PASS='Local-Only-Passphrase-47'


class PlayModePreferenceTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user('play-mode@example.test',PASS,is_verified=True)
        self.client=Client(enforce_csrf_checks=True)
        self.csrf=self.client.get('/api/v1/session').json()['csrf_token']
        response=self.client.post('/api/v1/auth/login',{'email':self.user.email,'password':PASS,'password_purpose_consent':True,'password_purpose_version':'password-account-v1'},content_type='application/json',HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(response.status_code,200,response.content);self.csrf=response.json()['csrf_token']

    def get(self):
        response=self.client.get('/api/v1/me/preferences');self.assertEqual(response.status_code,200,response.content)
        return response

    def patch(self,data,etag):
        return self.client.patch('/api/v1/me/preferences',data,content_type='application/json',HTTP_X_CSRFTOKEN=self.csrf,HTTP_IF_MATCH=etag)

    def test_default_is_empty(self):
        response=self.get();body=response.json()
        self.assertEqual(body['play_mode'],'')
        validate_schema(body,'Preferences')

    def test_patch_film_then_audio(self):
        before=self.get();version=before.json()['version']
        for mode in ['film','audio']:
            response=self.patch({'play_mode':mode},f'"v{version}"')
            self.assertEqual(response.status_code,200,response.content)
            body=response.json();validate_schema(body,'Preferences')
            self.assertEqual(body['play_mode'],mode);self.assertEqual(body['version'],version+1)
            self.assertEqual(Preferences.objects.get(user=self.user).play_mode,mode)
            version=body['version']

    def test_patch_rejects_unknown_value(self):
        before=self.get();version=before.json()['version']
        response=self.patch({'play_mode':'video'},before['ETag'])
        self.assertEqual(response.status_code,422,response.content)
        validate_schema(response.json(),'Problem');self.assertEqual(response.json()['code'],'validation_error')
        pref=Preferences.objects.get(user=self.user)
        self.assertEqual(pref.play_mode,'');self.assertEqual(pref.version,version)

    def test_stale_version_is_412(self):
        before=self.get()
        first=self.patch({'play_mode':'film'},before['ETag']);self.assertEqual(first.status_code,200,first.content)
        stale=self.patch({'play_mode':'audio'},before['ETag'])
        self.assertEqual(stale.status_code,412,stale.content)
        validate_schema(stale.json(),'Problem');self.assertEqual(stale.json()['code'],'version_conflict')
        pref=Preferences.objects.get(user=self.user)
        self.assertEqual(pref.play_mode,'film');self.assertEqual(pref.version,first.json()['version'])

    def test_database_constraint(self):
        self.assertEqual(connection.vendor,'postgresql')
        self.get();pref=Preferences.objects.get(user=self.user)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Preferences.objects.filter(pk=pref.pk).update(play_mode='x')
        pref.refresh_from_db();self.assertEqual(pref.play_mode,'')
