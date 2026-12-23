"""Local-only settings for the whole-site browser pass of the Thread and Tongues design (e2e/local/run-tt-pages.sh):
the new design, sound, offline reading and email sign-in on, and every stored file in the run's own folder."""
import os
from pathlib import Path

from config.settings import *  # noqa: F401,F403
from config.settings import FEATURES as _FEATURES, LOCAL

assert LOCAL, 'local only'
_WORK = Path(os.environ['TT_PAGES_WORK'])
MAISON_DESIGN = os.getenv('MAISON_DESIGN', 'tt')
MEDIA_ROOT = _WORK / 'media'
EMAIL_FILE_PATH = _WORK / 'mail'
DEBUG = False  # the site's own pages for a missing page and a failure, not Django's
FEATURES = {**_FEATURES, 'audio': True, 'email_link': True, 'offline_text_audio': True}
