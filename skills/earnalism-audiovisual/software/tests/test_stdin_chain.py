"""A chain of eav commands fed to a shell on stdin must run to its end (8 Dec 2026 retrospective:
`film ...; film-score ...; qc ...` stopped after film's last line). ffmpeg children without -nostdin
read the inherited stdin and swallowed the shell's next lines; `python3 -m eav.cli` now points fd 0 at
/dev/null before it runs anything."""
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SOFTWARE = Path(__file__).resolve().parent.parent

PROBE = textwrap.dedent("""
    import subprocess, sys
    if sys.argv[1] == "detach":
        from eav import cli
        cli._detach_stdin()
    # the same call shape as eav.film._ffmpeg: no -nostdin, stdin inherited
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-f", "lavfi", "-i",
                    "color=c=black:s=64x64:d=3", "-t", "3", "out.mp4"], check=True)
    print("film last line")
""")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("bash"), "needs ffmpeg and bash")
class StdinChainTests(unittest.TestCase):
    def chain(self, mode):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "probe.py").write_text(PROBE, encoding="utf-8")
            script = f"PYTHONPATH={SOFTWARE} {sys.executable} probe.py {mode}\necho NEXT-COMMAND-RAN\n"
            r = subprocess.run(["bash", "-s"], input=script, cwd=d, capture_output=True, text=True, timeout=120)
            return r.stdout

    def test_control_ffmpeg_inheriting_stdin_eats_the_next_line(self):
        out = self.chain("plain")
        self.assertIn("film last line", out)
        self.assertNotIn("NEXT-COMMAND-RAN", out)

    def test_detached_stdin_lets_the_chain_continue(self):
        out = self.chain("detach")
        self.assertIn("film last line", out)
        self.assertIn("NEXT-COMMAND-RAN", out)


if __name__ == "__main__":
    unittest.main()
