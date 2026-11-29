"""Earnalism social-media kit: live catalogue and weekly draft posts. Posts nothing, calls no provider."""
import sys
from pathlib import Path

_EAV = Path(__file__).resolve().parents[3] / "earnalism-audiovisual" / "software"
if str(_EAV) not in sys.path:
    sys.path.insert(0, str(_EAV))

REPO = Path(__file__).resolve().parents[4]
FONTS = {"bn": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "en": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}
