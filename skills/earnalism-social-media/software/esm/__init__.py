"""Earnalism social-media kit: live catalogue and weekly draft posts. Posts nothing, calls no provider."""
import sys
from pathlib import Path

_EAV = Path(__file__).resolve().parents[3] / "earnalism-audiovisual" / "software"
if str(_EAV) not in sys.path:
    sys.path.insert(0, str(_EAV))

REPO = next((d for d in Path(__file__).resolve().parents if (d / "manage.py").is_file()),
            Path(__file__).resolve().parents[4])  # the repository root: the directory with manage.py
FONTS = {"bn": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "en": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}
