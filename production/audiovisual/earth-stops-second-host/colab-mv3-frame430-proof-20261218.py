"""One CPU frame via the installed `colab exec -f` mechanism; inert by default.

Preparation only. Never allocates, authenticates, installs, downloads, uploads,
reserves units, selects a GPU, or renders a sequence. Principal stages the pinned
files through the existing private route and logs the forecast before execution.
The operator must stop the runtime after delivery; this file cannot release it.
"""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time

FRAME = 430
RENDER_TIMEOUT_SECONDS = 1800
SHOT_SHA256 = "5fb3c6d48f529e54188a4cb818c24e8d5a11c40e4c29b6dc82b11655f4d269d1"
EXPECTED_DATA = {
    "day_8192.png": "b6141588763e64c2530bfaad732a94ba30100d84f6898391c4d6012a6f79f973",
    "water_mask.png": "8b1147a475fccae50a14964c52b73e38ea14ed28526d9c3bdf54bd1d9ea2eeb5",
    "night_soft.png": "b927338e6a3d12fcdc470bd133a7fbc154c7a45dde4ce8079a2bb52bfde41cd5",
    "cloud_combined_2048.tif": "cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c",
}


EXPECTED_CODE = {'atmosphere_pass.py': '9ccab199a79e5e61cff9246e821b4a0af3f8df656e76f5d2beb32b2a7bf8db61',
 'author_shots.py': '50a002a642afd258f017d21601d4c8cdfa67df6fa9f88dbca3ec983f9dfc76bb',
 'check_registration.py': 'd6e08008244ff918b9f3a5702f655a061010dd9fc6102385ce100ca9867f53cd',
 'clean_cloud_map.py': '2a1a127171206112caa01a42509710b19be6112f425dddd2554a71cd844d1ccc',
 'day_length_chart.py': '6479cf3e5d481781e96997e3903d7d2af673ca65b9937a84d5c3874fee73bd3c',
 'derive_cloud_map.py': '9be984c978f0580843b36370d1231a88af5834dced55cfef854b737c5418afc9',
 'derive_day_8k.py': '658e4abdedcba01728aab26f398065a83156bf89f90da7ecda93f6a986089e15',
 'derive_night_soft.py': '9bbac5bf27213f81ec7c33b0ffe0e91699c9cb2e8efab38b2d218bd50eba87b9',
 'derive_sea_ice.py': 'fa0b15737bfaa8305038c17d5479f7dd49d63df04c56b4723cacbd0ba3dbd887',
 'derive_water_mask.py': '3114b5eec3b69fc3164ca728f5ad85e05117bf5ab92335b956963fee1d6532cc',
 'earth_scene.py': '5866a34b202be165a683a2c5ef3a1b53aeba803e2b43410168c2e4db4ae0e470',
 'earth_spec.py': '17cf8590a3a12adac65996a633972f3747504bb684bbb91aff53e63b7a760f4f',
 'earth_spin.py': 'de8cdf526745be50455f84410d2d9ab312d1a1698cac7385e495b508fbae07ec',
 'fetch_earth_data.py': 'b85e9d17f7480585d6af24de5546267e255396d148fe0287cdccc321cd488caf',
 'fetch_earth_map.py': 'b9d99eacc53bc5df051ad242d51c54056bc08f90f9599d4bf3173f52e5850c91',
 'limb_atmosphere.py': '50e8ccb33bf3ac13a925359298ba0bf3e3206808140b8b1e4177a08b53ddd5cc',
 'limb_spec.py': '5e1b108925cba60513303f500a93d708820d8a131bc622f6d4af9dadd092b855',
 'prepare_earth_data.py': '0f74fc1d4817f06a268fbe7e6189b6fbcde4568c63ae32263c3c08a8ba88bfc8'}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pinned(root, relative, expected):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("a relative pinned file is required")
    raw = root / relative
    path = raw.resolve()
    path.relative_to(root)
    if not stat.S_ISREG(raw.lstat().st_mode) or path != raw:
        raise ValueError("pinned inputs must be regular files without symlink components")
    if digest(path) != expected:
        raise ValueError("a staged input hash differs")
    return path


def main():
    if os.environ.get("EAV_RUN_MV3_FRAME430") != "1":
        print("PREPARATION_ONLY: no execution requested")
        return 0
    root = Path(os.environ.get("EAV_MV3_PROOF_ROOT", "/content/eav-mv3-proof")).resolve()
    if sys.platform != "linux" or not root.is_relative_to(Path("/content")):
        raise ValueError("this proof requires the already allocated Colab Linux runtime")
    manifest = json.loads((root / "runtime-inputs.json").read_bytes())
    if manifest.get("schema") != "eav.mv3-proof-runtime-inputs/1":
        raise ValueError("principal's staged input manifest is missing")
    if not manifest.get("principal_forecast_record") or manifest.get("mac_not_resumed") is not True:
        raise ValueError("forecast/one-owner reconciliation is not recorded")
    if manifest.get("renderer_commit") != "a3e0e5643e422da6d3cc4b9da62046a36606be25":
        raise ValueError("renderer revision differs")
    if manifest.get("frame") != FRAME or manifest.get("data_sha256") != EXPECTED_DATA:
        raise ValueError("only assigned frame430 and exact production inputs are admitted")
    code = manifest.get("code_sha256")
    if code != EXPECTED_CODE:
        raise ValueError("hash-bound renderer code closure required")
    if code.get("earth_scene.py") != "5866a34b202be165a683a2c5ef3a1b53aeba803e2b43410168c2e4db4ae0e470":
        raise ValueError("CPU renderer entrypoint differs")
    pins = [("code/" + n, h) for n, h in code.items()]
    pins += [("data/" + n, h) for n, h in EXPECTED_DATA.items()]
    pins.append(("shot/mv-3.json", SHOT_SHA256))
    paths = [pinned(root, name, h) for name, h in pins]
    if set(p.name for p in (root / "code").glob("*.py")) != set(code):
        raise ValueError("renderer code closure has unpinned Python files")
    shot = json.loads((root / "shot/mv-3.json").read_bytes())
    if (shot["render"]["width"], shot["render"]["height"], shot["render"]["samples"]) != (2560, 1440, 48):
        raise ValueError("native1440/48 proof parameters differ")
    if shot["frames"]["end"] != FRAME:
        raise ValueError("wrong shot timing revision")
    import shutil
    if shutil.disk_usage(root).free < 16 * 1024 ** 3:
        raise ValueError("proof requires16GiB free runtime scratch after staging")
    mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    available = int(mem["MemAvailable"].strip().split()[0]) * 1024
    if available < 24 * 1024 ** 3:
        raise ValueError("proof requires24GiB available RAM; not measured workload peak")
    packages = {n: importlib.metadata.version(n) for n in ("bpy", "numpy", "OpenEXR", "Pillow")}
    if packages["bpy"] != "5.3.1":
        raise ValueError("unqualified Blender version")
    out = root / "frame430-output"
    out.mkdir(exist_ok=False)
    started = time.monotonic()
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    argv = [sys.executable, "-I", str(root / "code/earth_scene.py"),
            str(root / "shot/mv-3.json"), str(out), "--data", str(root / "data"),
            "--frames", "430", "430"]
    with (out / "renderer.log").open("xb") as log:
        proc = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT,
                                env=env, start_new_session=True)
        try:
            rc = proc.wait(timeout=RENDER_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise ValueError("single-frame hard timeout; reconcile retained partial output") from None
    if rc != 0:
        raise ValueError("CPU renderer returned nonzero; reconcile retained output")
    for (name, h), old_path in zip(pins, paths):
        if pinned(root, name, h) != old_path:
            raise ValueError("a pinned input changed during execution")
    png = out / "mv-3_0430.png"
    from PIL import Image
    with Image.open(png) as im:
        if im.size != (2560, 1440):
            raise ValueError("rendered dimensions differ")
        rgb_sha = hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()
    receipt = {"schema": "eav.mv3-colab-single-frame-proof/1", "frame": FRAME,
               "renderer_commit": manifest["renderer_commit"], "shot_sha256": SHOT_SHA256,
               "principal_forecast_record": manifest["principal_forecast_record"],
               "elapsed_render_seconds": time.monotonic() - started, "returncode": rc,
               "packages": packages, "CPU_only_renderer": True,
               "input_sha256": {n: h for n, h in pins},
               "PNG_sha256": digest(png), "RGB_sha256": rgb_sha,
               "bytes": png.stat().st_size, "cpu_count": os.cpu_count(),
               "admission": "PENDING independent reference comparison; no sequence authorized",
               "outputs": {p.name: {"sha256": digest(p), "bytes": p.stat().st_size}
                           for p in sorted(out.iterdir()) if p.is_file()},
               "transfer": "NOT_PERFORMED: existing private-store operator handoff required"}
    with (out / "proof-receipt.json").open("x") as handle:
        json.dump(receipt, handle, sort_keys=True, indent=2)
        handle.write("\n")
    print(json.dumps({"returncode": rc, "bytes": receipt["bytes"],
                      "PNG_sha256": receipt["PNG_sha256"], "admitted": False}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, importlib.metadata.PackageNotFoundError) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        raise SystemExit(2)
