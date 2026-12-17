"""Reproduce a private background-only proof for one recovered boy reference.

No provider, model, import, pick or approval. Requires the pinned original bytes.
The proposed mask can still be visually wrong; output always needs actual review.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SOURCE_SHA256 = '2e0eae51dc00bcb310780527295f09e2d6358da04f4d89a3c540fe3c6c2b5f0c'


def make_proof(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    checkout = Path(__file__).resolve().parents[4]
    if output.is_relative_to(checkout):
        raise ValueError('Proof output must stay outside the public checkout')
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('Source hash differs; this recipe is for one exact recovered image')
    image = np.array(Image.open(source).convert('RGB'))
    if image.shape != (1328, 1328, 3):
        raise ValueError('Source dimensions differ')
    candidate, mask_path = output/'candidate.png', output/'mask.png'
    if candidate.exists() or mask_path.exists():
        raise FileExistsError('Preserve existing proofs; use a new output directory')
    cv2.setRNGSeed(0)
    cv2.setNumThreads(1)
    labels = np.zeros(image.shape[:2], np.uint8)
    cv2.grabCut(cv2.cvtColor(image, cv2.COLOR_RGB2BGR), labels, (450, 80, 450, 1150),
                np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64), 5, cv2.GC_INIT_WITH_RECT)
    raw = ((labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)).astype(np.uint8)*255
    contours, _ = cv2.findContours(raw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError('No foreground contour; do not manufacture a usable proof')
    foreground = np.zeros(raw.shape, np.uint8)
    cv2.drawContours(foreground, [max(contours, key=cv2.contourArea)], -1, 255, thickness=cv2.FILLED)
    allowed = foreground == 0
    edited = image.copy()
    edited[allowed] = [238, 233, 223]
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    Image.fromarray(edited).save(candidate)
    Image.fromarray(allowed.astype(np.uint8)*255).save(mask_path)
    candidate.chmod(0o600)
    mask_path.chmod(0o600)
    decoded = np.array(Image.open(candidate).convert('RGB'))
    changed_outside = int(np.any(decoded != image, axis=2)[~allowed].sum())
    if changed_outside or source.read_bytes() != data:
        raise ValueError('Preservation invariant failed; reject this proof')
    return {'source_sha256': SOURCE_SHA256,
            'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
            'mask_sha256': hashlib.sha256(mask_path.read_bytes()).hexdigest(),
            'opencv': cv2.__version__, 'outside_mask_changed_pixels': changed_outside,
            'source_unchanged': True, 'hem_modified': False, 'paid_calls': 0,
            'verdict': 'NEEDS_ACTUAL_VISUAL_AND_RECIPROCAL_REVIEW'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(make_proof(args.source, args.out), indent=2))
