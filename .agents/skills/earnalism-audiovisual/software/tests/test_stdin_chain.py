"""A chain of eav commands fed to a shell on stdin must run to its end (8 Dec 2026 retrospective:
`film ...; film-score ...; qc ...` stopped after film's last line). ffmpeg children without -nostdin
read the inherited stdin and swallowed the shell's next lines; `python3 -m eav.cli` now points fd 0 at
/dev/null before it runs anything.

The ffmpeg control depends on the ffmpeg build, and says so: up to ffmpeg 7 a run without -nostdin reads keys from
any inherited stdin; ffmpeg 8 first asks whether stdin is a terminal (TCGETS) and leaves a pipe alone, so on
ffmpeg 8 (the CI runner's 8.0.1) the shell's next line survives even without the detach. A child that does read
its inherited stdin (`cat`) is the control on every build: it eats the next line unless the CLI has detached
stdin, which is what `_detach_stdin` guards against for every child, ffmpeg or not."""
import re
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
    if sys.argv[2] == "ffmpeg":
        # the same call shape as eav.film._ffmpeg: no -nostdin, stdin inherited
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-f", "lavfi", "-i",
                        "color=c=black:s=64x64:d=3", "-t", "3", "out.mp4"], check=True)
    else:
        # a child that reads whatever stdin it inherits, on every toolchain
        subprocess.run(["cat"], stdout=subprocess.DEVNULL, check=True)
    print("film last line")
""")


def ffmpeg_major():
    """The installed ffmpeg's major version, or None for a build that names none (a git snapshot)."""
    out = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout
    m = re.match(r"ffmpeg version n?(\d+)\.", out)
    return int(m.group(1)) if m else None


def ffmpeg_reads_a_piped_stdin() -> bool:
    """Up to ffmpeg 7, yes; ffmpeg 8 reads keys only from a terminal (a snapshot build is taken as current)."""
    major = ffmpeg_major()
    return major is not None and major < 8


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("bash") and shutil.which("cat"), "needs ffmpeg, bash and cat")
class StdinChainTests(unittest.TestCase):
    def chain(self, mode, child="ffmpeg"):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "probe.py").write_text(PROBE, encoding="utf-8")
            script = f"PYTHONPATH={SOFTWARE} {sys.executable} probe.py {mode} {child}\necho NEXT-COMMAND-RAN\n"
            r = subprocess.run(["bash", "-s"], input=script, cwd=d, capture_output=True, text=True, timeout=120)
            return r.stdout

    def test_control_ffmpeg_inheriting_stdin_eats_the_next_line(self):
        """ffmpeg <= 7 swallows the next line; ffmpeg 8 does not read a piped stdin at all (see the module doc)."""
        out = self.chain("plain")
        self.assertIn("film last line", out)
        if ffmpeg_reads_a_piped_stdin():
            self.assertNotIn("NEXT-COMMAND-RAN", out)
        else:
            self.assertIn("NEXT-COMMAND-RAN", out)

    def test_control_child_reading_stdin_eats_the_next_line(self):
        out = self.chain("plain", "reader")
        self.assertIn("film last line", out)
        self.assertNotIn("NEXT-COMMAND-RAN", out)

    def test_detached_stdin_lets_the_chain_continue(self):
        for child in ("ffmpeg", "reader"):
            with self.subTest(child=child):
                out = self.chain("detach", child)
                self.assertIn("film last line", out)
                self.assertIn("NEXT-COMMAND-RAN", out)


if __name__ == "__main__":
    unittest.main()
