"""preflight-spend (spec 3.7): read the RunPod balance, the ElevenLabs credits and the vidIQ credits before any job and
stop with what is missing. A balance that cannot be read never passes: it is `unread`, and --require makes that a
stop. Only injected fakes here: no network, no provider call, no credential."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, spendcheck

NEED = {"runpod_usd": 12.5, "elevenlabs_credits": 40000, "vidiq_credits": 300}
_REAL_FETCHERS = spendcheck.real_fetchers


def spendcheck_real(env):
    """The real fetchers with no network: an opener that fails the test if a request is made."""
    def opener(req, timeout=None):
        raise AssertionError("no request without a key")
    return _REAL_FETCHERS(env=env, opener=opener)
SECRET = "rp_test_secret_value_never_printed"


def fakes(runpod=50.0, elevenlabs=90000, vidiq=1000):
    def value(v):
        def f():
            if isinstance(v, Exception):
                raise v
            return v
        return f
    return {"runpod": value(runpod), "elevenlabs": value(elevenlabs), "vidiq": value(vidiq)}


class CheckTests(unittest.TestCase):
    def test_all_ok(self):
        r = spendcheck.check(NEED, fakes(), require=list(spendcheck.PROVIDERS))
        self.assertTrue(r["ok"])
        self.assertTrue(r["covered"])
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["providers"]["runpod"], {"status": "ok", "have": 50.0, "need": 12.5, "source": "read"})
        self.assertEqual(r["providers"]["elevenlabs"], {"status": "ok", "have": 90000, "need": 40000,
                                                        "source": "read"})
        self.assertEqual(r["providers"]["vidiq"], {"status": "ok", "have": 1000, "need": 300, "source": "given"})
        self.assertIn("OK, the balances cover the planned jobs", spendcheck.report(r)[-1])
        self.assertTrue(any("(balance as given)" in line for line in spendcheck.report(r)))

    def test_low_balance_stops_with_the_shortfall(self):
        r = spendcheck.check(NEED, fakes(runpod=0.42))
        self.assertFalse(r["ok"])
        self.assertEqual(r["providers"]["runpod"]["status"], "low")
        self.assertEqual(len(r["problems"]), 1)
        msg = r["problems"][0]
        for word in ("runpod", "0.42", "12.5"):
            self.assertIn(word, msg)
        r = spendcheck.check(NEED, fakes(elevenlabs=39999))   # one short is short
        self.assertFalse(r["ok"])
        self.assertIn("elevenlabs", r["problems"][0])

    def test_unread_required_provider_stops(self):
        r = spendcheck.check(NEED, fakes(runpod=OSError("no route")), require=["runpod"])
        self.assertFalse(r["ok"])
        self.assertEqual(r["providers"]["runpod"]["status"], "unread")
        self.assertIsNone(r["providers"]["runpod"]["have"])
        self.assertIn("runpod", r["problems"][0])
        self.assertIn("unread", r["problems"][0])
        # a fetcher that returns something that is not a balance is unread too, never ok
        for bad in (None, "12", float("nan"), True):
            r = spendcheck.check(NEED, fakes(elevenlabs=bad), require=["elevenlabs"])
            self.assertEqual(r["providers"]["elevenlabs"]["status"], "unread", bad)
            self.assertFalse(r["ok"])
        r = spendcheck.check(NEED, {k: v for k, v in fakes().items() if k != "vidiq"}, require=["vidiq"])
        self.assertEqual(r["providers"]["vidiq"]["status"], "unread")
        self.assertFalse(r["ok"])

    def test_unread_optional_provider_warns(self):
        r = spendcheck.check(NEED, fakes(vidiq=RuntimeError("vidIQ is read through MCP")), require=["runpod"])
        self.assertTrue(r["ok"])
        self.assertEqual(r["providers"]["vidiq"]["status"], "unread")
        self.assertEqual(r["problems"], [])
        self.assertTrue(any("vidiq" in w and "unread" in w for w in r["warnings"]))
        self.assertTrue(any("WARNING" in line and "vidiq" in line for line in spendcheck.report(r)))
        self.assertFalse(r["covered"])   # vidIQ's need was given but its balance unread: never covered
        self.assertIn("NOT COVERED", spendcheck.report(r)[-1])
        self.assertIn("vidiq", spendcheck.report(r)[-1])
        r = spendcheck.check({**NEED, "vidiq_credits": None}, fakes(vidiq=RuntimeError("x")), require=["runpod"])
        self.assertTrue(r["covered"])    # vidIQ not planned (no need given): runpod and elevenlabs read and cover
        self.assertEqual(r["providers"]["vidiq"]["status"], "not_planned")

    def test_reviewer_no_key_case_never_says_covered(self):
        """Review I5 case 1: no RUNPOD_API_KEY and no ELEVENLABS_API_KEY, needs given, nothing required. Nothing was
        read, so the verdict never says the balances cover the planned jobs."""
        def opener(req, timeout=None):
            raise AssertionError("no request without a key")
        r = spendcheck.check({"runpod_usd": 25, "elevenlabs_credits": 40000, "vidiq_credits": 300},
                             spendcheck.real_fetchers(env={}, opener=opener))
        self.assertFalse(r["covered"])
        out = spendcheck.report(r)
        self.assertFalse(any("OK, the balances cover" in line for line in out), out)
        self.assertIn("NOT COVERED", out[-1])
        r = spendcheck.check({"runpod_usd": 25, "elevenlabs_credits": 40000, "vidiq_credits": 300},
                             spendcheck.real_fetchers(env={}, opener=opener), require=["runpod"])
        self.assertFalse(r["ok"])

    def test_reviewer_us0_case_a_required_need_must_be_given(self):
        """Review I5 case 2: --require runpod with --runpod-usd forgotten and a US$0.00 balance is a stop, never ok."""
        r = spendcheck.check({"runpod_usd": None, "elevenlabs_credits": None, "vidiq_credits": None},
                             fakes(runpod=0.0), require=["runpod"])
        self.assertFalse(r["ok"])
        self.assertFalse(r["covered"])
        self.assertEqual(r["providers"]["runpod"]["status"], "need_unknown")
        self.assertIn("--runpod-usd", r["problems"][0])
        self.assertEqual(r["providers"]["vidiq"]["status"], "not_planned")
        # an explicit need of 0 is a given need, and US$0 covers it
        r = spendcheck.check({"runpod_usd": 0, "elevenlabs_credits": None, "vidiq_credits": None},
                             fakes(runpod=0.0), require=["runpod"])
        self.assertTrue(r["ok"] and r["covered"])

    def test_need_and_require_are_validated(self):
        with self.assertRaises(ValueError):
            spendcheck.check({"runpod_usd": -1, "elevenlabs_credits": 0, "vidiq_credits": 0}, fakes())
        with self.assertRaises(ValueError):
            spendcheck.check({"runpod_usd": 1}, fakes())
        with self.assertRaises(ValueError):
            spendcheck.check(NEED, fakes(), require=["modal"])


class FakeResponse:
    def __init__(self, body):
        self.body, self.status = json.dumps(body).encode(), 200

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class RealFetcherTests(unittest.TestCase):
    """The real fetchers' requests, through an injected opener: nothing leaves this process."""

    def test_runpod_and_elevenlabs_requests(self):
        seen = []

        def opener(req, timeout=None):
            seen.append((req.full_url, req.get_method(), dict(req.header_items()), req.data, timeout))
            if "runpod" in req.full_url:
                return FakeResponse({"data": {"myself": {"clientBalance": 7.25}}})
            return FakeResponse({"character_limit": 100000, "character_count": 61000})

        env = {"RUNPOD_API_KEY": SECRET, "ELEVENLABS_API_KEY": "el_test_secret"}
        f = spendcheck.real_fetchers(vidiq_balance=500, env=env, opener=opener)
        self.assertEqual(f["runpod"](), 7.25)
        self.assertEqual(f["elevenlabs"](), 39000)
        self.assertEqual(f["vidiq"](), 500)
        (u1, m1, h1, d1, t1), (u2, m2, h2, d2, t2) = seen
        self.assertEqual((u1, m1, t1), ("https://api.runpod.io/graphql", "POST", 20))
        self.assertEqual(json.loads(d1), {"query": "{ myself { clientBalance } }"})
        self.assertNotIn(SECRET, u1)
        self.assertEqual((u2, m2, t2), ("https://api.elevenlabs.io/v1/user/subscription", "GET", 20))

    def test_missing_keys_and_vidiq_are_unread(self):
        def opener(req, timeout=None):
            raise AssertionError("no request without a key")
        f = spendcheck.real_fetchers(env={}, opener=opener)
        r = spendcheck.check(NEED, f, require=["runpod", "elevenlabs"])
        self.assertFalse(r["ok"])
        self.assertEqual({p["status"] for p in r["providers"].values()}, {"unread"})
        self.assertTrue(all(SECRET not in line for line in spendcheck.report(r)))

    def test_a_provider_error_never_prints_the_key(self):
        def opener(req, timeout=None):
            raise OSError("connection refused")
        r = spendcheck.check(NEED, spendcheck.real_fetchers(env={"RUNPOD_API_KEY": SECRET}, opener=opener),
                             require=["runpod"])
        self.assertEqual(r["providers"]["runpod"]["status"], "unread")
        self.assertNotIn(SECRET, json.dumps(r) + "\n".join(spendcheck.report(r)))


class CliTests(unittest.TestCase):
    def run_cli(self, *argv, fetchers):
        orig = spendcheck.real_fetchers
        spendcheck.real_fetchers = lambda **kw: fetchers(**kw)
        self.addCleanup(setattr, spendcheck, "real_fetchers", orig)
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cli.main(["preflight-spend", "--root", str(Path(t.name)), *map(str, argv)])
        return code, buf.getvalue()

    def test_cli_exit_codes(self):
        code, out = self.run_cli("--runpod-usd", 12.5, "--elevenlabs-credits", 40000, "--vidiq-credits", 300,
                                 "--vidiq-balance", 900, "--require", "runpod,elevenlabs,vidiq",
                                 fetchers=lambda **kw: fakes(vidiq=kw["vidiq_balance"]))
        self.assertEqual(code, 0, out)
        self.assertIn("OK, the balances cover the planned jobs", out)
        code, out = self.run_cli("--require", "runpod", fetchers=lambda **kw: fakes(runpod=0.0))
        self.assertEqual(code, 1, out)   # the reviewer's US$0 case: --runpod-usd forgotten
        self.assertIn("--runpod-usd", out)
        self.assertNotIn("OK, the balances cover", out)
        code, out = self.run_cli("--runpod-usd", 25, "--elevenlabs-credits", 40000, "--require", "",
                                 fetchers=lambda **kw: spendcheck_real(env={}))   # no keys, nothing required
        self.assertEqual(code, 1, out)   # re-review I5: US$25 needed and nothing read exits 1
        self.assertNotIn("OK, the balances cover", out)
        self.assertIn("NOT COVERED", out)
        code, out = self.run_cli(fetchers=lambda **kw: fakes())   # no need given and nothing required
        self.assertEqual(code, 1, out)
        self.assertIn("NOT CHECKED", out)
        self.assertNotIn("OK, the balances cover", out)
        code, out = self.run_cli("--runpod-usd", 12.5, "--vidiq-credits", 300, "--require", "runpod",
                                 fetchers=lambda **kw: fakes(vidiq=RuntimeError("no MCP read")))
        self.assertEqual(code, 1, out)   # runpod covered, vidIQ unread though not required: exit 1
        code, out = self.run_cli("--runpod-usd", 12.5, fetchers=lambda **kw: fakes())
        self.assertEqual(code, 0, out)   # the one given need was read and covered
        self.assertIn("OK, the balances cover the planned jobs (read: runpod)", out)
        code, out = self.run_cli("--runpod-usd", 25, "--require", "runpod",
                                 fetchers=lambda **kw: spendcheck_real(env={}))   # no key, runpod required
        self.assertEqual(code, 1, out)
        self.assertIn("unread", out)
        code, out = self.run_cli("--runpod-usd", 12.5, fetchers=lambda **kw: fakes(runpod=0.0))
        self.assertEqual(code, 1, out)
        self.assertIn("runpod", out)
        code, out = self.run_cli("--runpod-usd", 1, "--require", "runpod,elevenlabs",
                                 fetchers=lambda **kw: fakes(elevenlabs=OSError("down")))
        self.assertEqual(code, 1, out)
        self.assertIn("elevenlabs", out)


    def test_require_defaults_to_every_provider_with_a_need(self):
        """Task R: without --require, every provider with a given need must be read; an unread one is a STOP."""
        code, out = self.run_cli("--runpod-usd", 25, "--elevenlabs-credits", 40000,
                                 fetchers=lambda **kw: spendcheck_real(env={}))
        self.assertEqual(code, 1, out)
        self.assertIn("--require runpod stops on an unread balance", out)
        self.assertIn("--require elevenlabs stops on an unread balance", out)

    def test_runpod_need_from_the_open_requests(self):
        """--runpod-requests: the need is the open RunPod requests' planned draw (here their worst cases, as no expected_usd
        is recorded) times the headroom; none open is unknown, never 0."""
        import json as _json
        from eav import modal_requests
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        root = Path(t.name) / "production" / "audiovisual" / "x"
        root.mkdir(parents=True)
        reqs = modal_requests.requests_dir(root)
        reqs.mkdir(parents=True)
        for job, status, backend, usd in (("a", "requested", "runpod", 4.5), ("b", "running", "runpod", 3.0),
                                          ("c", "done", "runpod", 9.0), ("d", "requested", "modal", 7.0)):
            (reqs / f"{job}.json").write_text(_json.dumps({"job_id": job, "status": status, "backend": backend,
                                                           "worst_case_usd": usd}))
        orig = spendcheck.real_fetchers
        spendcheck.real_fetchers = lambda **kw: fakes(runpod=7.0)
        self.addCleanup(setattr, spendcheck, "real_fetchers", orig)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(["preflight-spend", "--root", str(root), "--runpod-requests"])
        self.assertEqual(code, 1, buf.getvalue())   # 7.0 < (4.5 + 3.0) * 1.25
        self.assertIn("short by 2.375", buf.getvalue())
        for p in reqs.glob("*.json"):
            p.unlink()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(["preflight-spend", "--root", str(root), "--runpod-requests", "--require", "runpod"])
        self.assertEqual(code, 1, buf.getvalue())
        self.assertIn("none open (the need is unknown, not 0)", buf.getvalue())
        self.assertIn("need_unknown", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
