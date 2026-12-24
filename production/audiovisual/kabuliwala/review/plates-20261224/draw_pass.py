"""One free edit of the mountain pass on Cloudflare Workers AI (FLUX.2 klein 4B, Apache-2.0), in the owner's own
account inside the daily free allowance. About 110 neurons. It refuses to run again over an existing output.
Run from the title root: python3 review/plates-20261224/draw_pass.py"""
import base64, hashlib, io, json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "pass-klein-raw.png"
SOURCE = "sheets/sheets-kabuliwala-20261215-l4of5/plate-pass-vision-day--c2.png"
MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
PROMPT = ("Edit image 0. Remove all the houses on both sides, their roofs and doors, the old man, the candle and the "
          "leaning wooden post. Where they stood, the steep red-brown rocky mountainsides continue all the way down "
          "to the sandy track, with a few boulders at their feet. Keep the sky, the distant mountains, the winding "
          "sandy track, the colours, the light and the flat cartoon ink-line style exactly the same. "
          "No people, no animals, no buildings, no lamps, no text.")

if OUT.exists():
    sys.exit(f"{OUT.name} exists; not drawing again")
auth = ["-H", "Authorization: Bearer placeholder"]
account = json.loads(subprocess.check_output(["curl", "-sS", *auth, "https://api.cloudflare.com/client/v4/accounts"]))
url = f"https://api.cloudflare.com/client/v4/accounts/{account['result'][0]['id']}/ai/run/{MODEL}"
with tempfile.NamedTemporaryFile(suffix=".png") as small:
    Image.open(SOURCE).convert("RGB").resize((496, 496), Image.LANCZOS).save(small.name)
    reply = json.loads(subprocess.check_output(
        ["curl", "-sS", *auth, "--form-string", f"prompt={PROMPT}", "--form-string", "width=1024",
         "--form-string", "height=1024", "--form-string", "seed=20261224", "-F", f"input_image_0=@{small.name}", url]))
if not reply.get("success", "result" in reply):
    sys.exit(f"refused: {reply.get('errors')}")
data = base64.b64decode(reply["result"]["image"])
Image.open(io.BytesIO(data)).convert("RGB").save(OUT)
(HERE / "pass-klein-record.json").write_text(json.dumps({
    "model": MODEL, "licence": "Apache-2.0 (black-forest-labs/FLUX.2-klein-4B model card)", "seed": 20261224,
    "prompt": PROMPT, "source": SOURCE, "source_sha256": hashlib.sha256(Path(SOURCE).read_bytes()).hexdigest(),
    "output": OUT.name, "output_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(), "size": [1024, 1024],
    "cost": "Cloudflare Workers AI daily free allowance, about 110 neurons; no charge"}, indent=1) + "\n")
print("drawn")
