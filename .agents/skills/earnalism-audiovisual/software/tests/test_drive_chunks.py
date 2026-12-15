"""scripts/drive_chunks.py + join_chunks.py: split big job outputs into parts in a Colab fake, rejoin them, verify hashes."""
import json, os, subprocess, sys, tempfile, types, unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class DriveChunksTest(unittest.TestCase):
    def test_split_then_join(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "production" / "audiovisual" / "tt"
            (td / "production/audiovisual/codex-prompts").mkdir(parents=True)
            r = subprocess.run([sys.executable, str(SCRIPTS / "drive_chunks.py"), str(root), "s1", "job-a", "--branch", "b"],
                               capture_output=True, text=True, cwd=td)
            self.assertEqual(r.returncode, 0, r.stderr)
            nb = json.loads((root / "batches/chunks-s1/drive_chunks.ipynb").read_text())
            code = "".join(nb["cells"][2]["source"]).replace("/content/drive/MyDrive/earnalism-audiovisual/tt", str(td / "drive"))
            src = td / "drive" / "job-a"
            src.mkdir(parents=True)
            big, small = os.urandom(8 * 1024 * 1024 * 2 + 77), b"small"
            (src / "manifest.json").write_text("{}")
            (src / "big.mp4").write_bytes(big)
            (src / "small.png").write_bytes(small)
            (src / "inputs.zip").write_bytes(big)
            (src / "film_clips.ipynb").write_bytes(big)
            ended = []
            colab = types.ModuleType("google.colab")
            colab.drive = types.SimpleNamespace(mount=lambda *a, **k: None)
            colab.runtime = types.SimpleNamespace(unassign=lambda: ended.append(1))
            colab.__path__ = []
            google = sys.modules.get("google") or types.ModuleType("google")
            google.__path__ = getattr(google, "__path__", [])
            saved = {k: sys.modules.get(k) for k in ("google", "google.colab")}
            sys.modules["google"], sys.modules["google.colab"] = google, colab
            try:
                exec(compile(code.replace("RUN is not True", "False"), "<chunks>", "exec"), {})
            finally:
                for k, v in saved.items():
                    if v is None:
                        sys.modules.pop(k, None)
                    else:
                        sys.modules[k] = v
            self.assertEqual(ended, [1])
            chunks = td / "drive" / "_chunks" / "job-a"
            self.assertEqual(sorted(p.name for p in chunks.iterdir() if p.name.endswith(".parts.json")), ["big.mp4.parts.json"])
            self.assertEqual(len(list(chunks.glob("big.mp4.part*"))) - 1, 3)  # 3 parts (+ the parts.json matches the glob)
            self.assertEqual(sorted(p.name for p in src.iterdir()), ["big.mp4", "film_clips.ipynb", "inputs.zip", "manifest.json", "small.png"])
            out = td / "out"
            r = subprocess.run([sys.executable, str(SCRIPTS / "join_chunks.py"), str(chunks), str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual((out / "big.mp4").read_bytes(), big)
            (chunks / "big.mp4.part001").write_bytes(b"x")
            r = subprocess.run([sys.executable, str(SCRIPTS / "join_chunks.py"), str(chunks), str(td / "out2")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
