"""Seed a fresh, migrated, local-only database for e2e/local/tt-pages.spec.mjs. Run by e2e/local/run-tt-pages.sh.

Two titles have a synthetic tone for narration, a sample and no film; the rest is what web.tt_testing.seed_whole_site
puts on every page. With TT_PAGES_LONG=1 every title is 120 characters without a break. Writes the addresses, the
accounts and the page for closed regions to TT_PAGES_SEED_OUT."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import Mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import transaction
from django.http import HttpResponse
from django.test import RequestFactory, override_settings

from library import storage
from operations.middleware import OriginMiddleware
from web.test_tt_site import LONG_BENGALI, LONG_ENGLISH
from web.tt_testing import seed_whole_site

assert settings.LOCAL and not storage.is_r2() and settings.DATABASES['default']['HOST'] in ('127.0.0.1', 'localhost'), 'local only'
PASSWORD = 'Replica-Only-Thread-1222'
SECONDS = 110  # a sample may last two minutes at most

with tempfile.TemporaryDirectory(prefix='maison-tt-pages-') as folder:
    tone = Path(folder) / 'tone.mp3'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'sine=frequency=330:sample_rate=22050:duration={SECONDS}',
                    '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '48k', '-map_metadata', '-1', str(tone)], check=True)
    audio = tone.read_bytes()

with transaction.atomic():
    call_command('seed_local_pilot')
    people = {role: get_user_model().objects.create_user(f'tt-{role}@replica.test', PASSWORD, is_verified=True) for role in ('member', 'reviewer')}
    addresses = seed_whole_site(people['member'], people['reviewer'], audio, SECONDS,
                                (LONG_ENGLISH, LONG_BENGALI) if os.getenv('TT_PAGES_LONG') == '1' else (None, None))

# No local address gives the page for closed regions: only the production edge names a reader's country.
request = RequestFactory().get('/en/', HTTP_X_MAISON_ORIGIN='synthetic-origin-only', HTTP_X_MAISON_COUNTRY='FR')
request.request_id, request.territory = 'trace', 'ZZ'
with override_settings(LOCAL=False, INDIA_FIRST_LAUNCH_ENABLED=True, ORIGIN_SHARED_SECRET='synthetic-origin-only'):
    region = OriginMiddleware(Mock(return_value=HttpResponse()))(request)
assert region.status_code == 403
Path(os.environ['TT_PAGES_SEED_OUT']).write_text(json.dumps({
    'addresses': addresses, 'password': PASSWORD, 'people': {role: user.email for role, user in people.items()}, 'region': region.content.decode()}))
