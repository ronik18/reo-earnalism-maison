"""Scorecard: null-aware totals, conversion, decisions, native echo."""
import json
import tempfile
import unittest
from pathlib import Path

from esm import cli, scorecard

STAGES = ["signed_up", "verified", "started_reading", "completed_story", "pass_started"]


def row(week, source, campaign=None, **v):
    r = {"week": week, "source": source}
    if campaign:
        r["campaign"] = campaign
    for s in STAGES:
        r[s] = v.get(s, 0)
    return r


def funnel(rows, since="2026-11-02T00:00:00+00:00", until="2026-11-30T00:00:00+00:00"):
    return {"since": since, "until": until, "min_cell": 5, "rows": rows}


class ScorecardTests(unittest.TestCase):
    def test_null_sums_are_lower_bounds(self):
        f = funnel([row("w1", "facebook", "a", signed_up=6, verified=None),
                    row("w2", "facebook", "a", signed_up=7, verified=5)])
        c = scorecard.build(f)
        fb = c["by_source"]["facebook"]
        self.assertEqual(fb["signed_up"], {"known": 13, "complete": True, "display": "13"})
        self.assertEqual(fb["verified"], {"known": 5, "complete": False, "display": ">= 5"})

    def test_conversion_only_when_both_known(self):
        f = funnel([row("w1", "x", signed_up=10, verified=5, started_reading=None),
                    row("w2", "x", signed_up=10, verified=5, started_reading=None)])
        conv = scorecard.build(f)["by_source"]["x"]["conversion"]
        self.assertEqual(conv["signed_up->verified"], "50%")
        self.assertNotIn("verified->started_reading", conv)
        self.assertNotIn("started_reading->completed_story", conv)

    def test_zero_denominator_has_no_conversion(self):
        f = funnel([row("w1", "x", signed_up=0, verified=0)])
        self.assertEqual(scorecard.build(f)["by_source"]["x"]["conversion"], {})

    def test_by_campaign_and_repeat(self):
        f = funnel([row("w1", "facebook", "tagore", signed_up=9, verified=5),
                    row("w1", "facebook", "other", signed_up=9, verified=4),
                    row("w1", "x", "nulls", signed_up=None, verified=None)])
        c = scorecard.build(f)
        self.assertIn("tagore", c["by_campaign"])
        self.assertEqual([d["campaign"] for d in c["decisions"] if d["action"] == "repeat"], ["tagore"])

    def test_repeat_uses_known_part_of_null_sum(self):
        f = funnel([row("w1", "facebook", "c", verified=5), row("w2", "facebook", "c", verified=None)])
        self.assertEqual(len([d for d in scorecard.build(f)["decisions"] if d["action"] == "repeat"]), 1)

    def test_review_channel(self):
        f = funnel([row("w1", "facebook", signed_up=6)])
        c = scorecard.build(f, posted_sources=["facebook", "x", "Threads"])
        review = sorted(d["source"] for d in c["decisions"] if d["action"] == "review the channel")
        self.assertEqual(review, ["instagram", "x"])  # threads counts as instagram
        with self.assertRaises(ValueError):
            scorecard.build(f, posted_sources=["tiktok"])

    def test_no_review_when_window_short_or_null_signups(self):
        short = funnel([], since="2026-11-16T00:00:00+00:00", until="2026-11-30T00:00:00+00:00")
        self.assertEqual(scorecard.build(short, posted_sources=["x"])["decisions"], [])
        hidden = funnel([row("w1", "x", signed_up=None)])
        self.assertEqual([d for d in scorecard.build(hidden, posted_sources=["x"])["decisions"]
                          if d["action"] == "review the channel"], [])

    def test_no_decision_without_posted_sources(self):
        self.assertEqual(scorecard.build(funnel([]))["decisions"], [])

    def test_native_echo(self):
        csv_text = "platform,metric,value\nfacebook,reach,1200\ninstagram,saves,n/a\n"
        c = scorecard.build(funnel([]), native_csv=csv_text)
        self.assertEqual(c["native"], [{"platform": "facebook", "metric": "reach", "value": "1200"},
                                       {"platform": "instagram", "metric": "saves", "value": "n/a"}])
        self.assertIn("1200", scorecard.render(c))

    def test_previous_compare(self):
        prev = scorecard.build(funnel([row("w0", "x", signed_up=4)]))
        cur = scorecard.build(funnel([row("w1", "x", signed_up=10)]), previous=prev)
        self.assertEqual(cur["previous"]["signed_up_change"]["x"], 6)

    def test_render_shows_lower_bound_and_no_invented(self):
        f = funnel([row("w1", "x", "c", signed_up=None)])
        text = scorecard.render(scorecard.build(f))
        self.assertIn(">= 0", text)
        self.assertIn("min_cell", text)

    def test_real_funnel_report_shape(self):
        real = {"since": "2026-11-02T00:00:00+00:00", "until": "2026-11-30T09:15:42.123456+00:00", "min_cell": 5,
                "rows": [{"week": "2026-11-02", "source": "direct", "campaign": "", "signed_up": 7, "verified": 5,
                          "started_reading": None, "completed_story": None, "pass_started": None},
                         {"week": "2026-11-09", "source": "facebook", "campaign": "bicharak", "signed_up": None,
                          "verified": None, "started_reading": None, "completed_story": None, "pass_started": None}]}
        c = scorecard.build(real, posted_sources=["facebook"])
        self.assertEqual(c["by_source"]["direct"]["signed_up"]["display"], "7")
        self.assertEqual(c["hidden_signup_sources"], ["facebook"])
        self.assertEqual(c["decisions"], [])
        text = scorecard.render(c)
        self.assertIn("Signups hidden (<5) for: facebook", text)
        self.assertIn("source direct: signed_up->verified", text)

    def test_non_integer_rows_refused(self):
        for bad in ("5", 2.5, True, -1):
            with self.assertRaises(ValueError):
                scorecard.build(funnel([row("w", "x", signed_up=bad)]))

    def test_malformed_previous_refused(self):
        for prev in ({}, {"by_source": {"x": 1}}, []):
            with self.assertRaises(ValueError):
                scorecard.build(funnel([]), previous=prev)

    def test_native_pipe_escaped(self):
        c = scorecard.build(funnel([]), native_csv="platform,metric,value\nx,a|b,1\n")
        self.assertIn("a\\|b", scorecard.render(c))

    def test_conversion_for_campaign(self):
        c = scorecard.build(funnel([row("w", "x", "camp", signed_up=10, verified=5)]))
        self.assertIn("campaign camp: signed_up->verified 50%", scorecard.render(c))

    def test_cli_out_must_be_md_and_bad_previous(self):
        d = Path(tempfile.mkdtemp())
        (d / "f.json").write_text(json.dumps(funnel([])), encoding="utf-8")
        self.assertEqual(cli.main(["scorecard", "--funnel", str(d / "f.json"), "--out", str(d / "s.json")]), 2)
        self.assertEqual(cli.main(["scorecard", "--funnel", str(d / "f.json"), "--out", str(d / "s")]), 2)
        (d / "p.json").write_text("{}", encoding="utf-8")
        self.assertEqual(cli.main(["scorecard", "--funnel", str(d / "f.json"), "--previous", str(d / "p.json"),
                                   "--out", str(d / "s.md")]), 2)
        self.assertEqual(cli.main(["scorecard", "--funnel", str(d / "f.json"), "--out", str(d / "s.md")]), 0)
        self.assertTrue((d / "s.json").is_file())

    def test_cli(self):
        d = Path(tempfile.mkdtemp())
        (d / "f.json").write_text(json.dumps(funnel([row("w1", "x", signed_up=6)])), encoding="utf-8")
        (d / "n.csv").write_text("platform,metric,value\nx,views,5\n", encoding="utf-8")
        rc = cli.main(["scorecard", "--funnel", str(d / "f.json"), "--native", str(d / "n.csv"),
                       "--posted-sources", "x,facebook", "--out", str(d / "s.md")])
        self.assertEqual(rc, 0)
        text = (d / "s.md").read_text(encoding="utf-8")
        self.assertIn("review the channel", text)
        (d / "bad.json").write_text("{}", encoding="utf-8")
        self.assertEqual(cli.main(["scorecard", "--funnel", str(d / "bad.json"), "--out", str(d / "o.md")]), 2)


if __name__ == "__main__":
    unittest.main()
