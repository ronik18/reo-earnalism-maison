"""Isolate the intended frozen neighbour without generating or repainting pixels.

This creates a conditioning reference, not a shot or an accepted scene. Keep the
frozen original unchanged. No model, network, GPU or spending operation occurs.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

SOURCE_SHA256 = '97fe41471f64bb60e68c4999e46598edccf78b5af5f7d7499c1f8028e5af4ba2'
BOX = (865, 295, 1130, 615)


def prepare(source, output):
    source, output = Path(source), Path(output)
    if source.resolve() == output.resolve():
        raise ValueError('The frozen original cannot be the output')
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != SOURCE_SHA256:
        raise ValueError('Frozen reference hash differs')
    with Image.open(source) as original:
        if original.size != (1328, 1328) or original.mode != 'RGB':
            raise ValueError('Frozen reference dimensions or mode differ')
        crop = original.crop(BOX)
        pixels = crop.tobytes()
        if output.exists():
            with Image.open(output) as existing:
                if existing.mode != crop.mode or existing.size != crop.size or existing.tobytes() != pixels:
                    raise ValueError('Refusing to replace a different derivative')
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open('xb') as f:
                crop.save(f, format='PNG')
    with Image.open(output) as saved:
        if saved.tobytes() != pixels:
            raise ValueError('Saved crop changed decoded pixels')
    if source.read_bytes() != before:
        raise ValueError('Frozen original changed')
    return {'schema': 'eav.identity-isolation-proof/1',
            'source_sha256': SOURCE_SHA256, 'box_xyxy': list(BOX),
            'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
            'decoded_rgb_sha256': hashlib.sha256(pixels).hexdigest(),
            'size': [265, 320], 'source_unchanged': True,
            'pixel_exact_crop': True, 'person': 'rightmost neighbour, ash-grey hair and black moustache',
            'provider_calls': 0, 'scene_verdict': 'HOLD',
            'scope': 'Identity reference only; not a composited shot, motion, acting or accepted scene.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--receipt', required=True)
    args = parser.parse_args()
    result = prepare(args.source, args.output)
    receipt = Path(args.receipt)
    body = json.dumps(result, indent=2) + '\n'
    if receipt.exists():
        if receipt.read_text() != body:
            raise ValueError('Refusing to replace a different receipt or original')
    else:
        with receipt.open('x') as f:
            f.write(body)
    print(json.dumps(result))
