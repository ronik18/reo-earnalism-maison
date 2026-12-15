# Runs one Earnalism Colab batch notebook (colab_batch.ipynb, read from the Drive the colab CLI mounted) inside a
# `colab exec` session: the notebook's own code cells, unchanged, with RUN = True. Only two Colab-browser calls are
# replaced: drive.mount (Drive is already mounted by `colab drivemount`) and the Secrets read (no Secrets in a CLI
# session: it raises Colab's own SecretNotFoundError, so the notebooks and huggingface_hub fall back to no token; the
# sheets model Qwen/Qwen-Image is public). The notebook's code must match the build. Holds no secret: each job
# notebook reads its own exchange.json from its Drive folder, as in the browser. See colab-operations.md section 12.
# EAV_BATCH_SHA is the code hash (code_hash below), not the file's sha256: opening the notebook in Colab rewrites the file
# (metadata, outputs) and the owner may have set RUN = True, which changed the file hash on 14 Dec 2026 while every
# code cell stayed identical. Print a build's code hash with: python3 eav_cli_batch.py --hash colab_batch.ipynb
import hashlib, json, os, sys, time


def code_cells(raw: bytes) -> list:
    cells = ["".join(c["source"]) if isinstance(c["source"], list) else c["source"]
             for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
    if cells and cells[0].strip() in ("RUN = True", "RUN = False"):
        cells[0] = "RUN = False"
    return cells


def code_hash(raw: bytes) -> str:
    return hashlib.sha256("\n\x00\n".join(code_cells(raw)).encode()).hexdigest()


if len(sys.argv) == 3 and sys.argv[1] == "--hash":
    print(code_hash(open(sys.argv[2], "rb").read()))
    raise SystemExit(0)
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
if code_hash(raw) != SHA:
    raise SystemExit("batch notebook code differs from the build: " + NB)
cells = code_cells(raw)
if cells[0].strip() != "RUN = False":
    raise SystemExit("unexpected first cell: " + cells[0][:80])
g = globals()
g["RUN"] = True
print("eav_cli_batch: %s, %d cells, started %s" % (NB, len(cells) - 1, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), flush=True)
for i, src in enumerate(cells[1:], 1):
    print("--- batch cell %d" % i, flush=True)
    exec(compile(src, "<batch cell %d>" % i, "exec"), g)
print("eav_cli_batch: all cells ran", flush=True)
