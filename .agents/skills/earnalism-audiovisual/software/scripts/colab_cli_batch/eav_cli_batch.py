# Runs one Earnalism Colab batch notebook (colab_batch.ipynb, read from the Drive the colab CLI mounted) inside a
# `colab exec` session: the notebook's own code cells, unchanged, with RUN = True. Only two Colab-browser calls are
# replaced: drive.mount (Drive is already mounted by `colab drivemount`) and the Secrets read (no Secrets in a CLI
# session: it raises Colab's own SecretNotFoundError, so the notebooks and huggingface_hub fall back to no token; the
# sheets model Qwen/Qwen-Image is public). The notebook's sha256 must match the build. Holds no secret: each job
# notebook reads its own exchange.json from its Drive folder, as in the browser. See colab-operations.md section 12.
import hashlib, json, os, sys, time
import google.colab.drive as _drive, google.colab.userdata as _userdata
NB, SHA = os.environ["EAV_BATCH_NB"], os.environ["EAV_BATCH_SHA"]
if not os.path.isdir("/content/drive/MyDrive"):
    raise SystemExit("Drive is not mounted: run `colab drivemount -s <session>` first")
_drive.mount = lambda *a, **k: print("drive.mount skipped: Drive was mounted by the colab CLI", flush=True)
def _no_secrets(key, *a, **k):
    raise _userdata.SecretNotFoundError(key)
_userdata.get = _no_secrets
with open(NB, "rb") as f:
    raw = f.read()
if hashlib.sha256(raw).hexdigest() != SHA:
    raise SystemExit("batch notebook sha256 differs from the build: " + NB)
cells = ["".join(c["source"]) for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
if cells[0].strip() != "RUN = False":
    raise SystemExit("unexpected first cell: " + cells[0][:80])
g = globals()
g["RUN"] = True
print("eav_cli_batch: %s, %d cells, started %s" % (NB, len(cells) - 1, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), flush=True)
for i, src in enumerate(cells[1:], 1):
    print("--- batch cell %d" % i, flush=True)
    exec(compile(src, "<batch cell %d>" % i, "exec"), g)
print("eav_cli_batch: all cells ran", flush=True)
