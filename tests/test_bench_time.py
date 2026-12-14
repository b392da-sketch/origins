"""The benchmark summary's rules (gates/bench_summary.py; docs/SCALE_DESIGN_NOTE.md, section 2)."""
import unittest

from gates import bench_summary as S


def run(year, spy, peaks=(1.0, 2.0, 3.0), rs=100.0, digest="d", profiled=False, bands=49000):
    return {"fixture": {"year": year}, "profiled": profiled, "code": "c", "env": {"cpu": "x"},
            "world": {"bands": bands, "people": 6_000_000, "events": 1},
            "run": {"s_per_year_mean": spy, "peak_gb": peaks[1]}, "restore": {"peak_gb": peaks[0]},
            "save": {"peak_gb": peaks[2]}, "peak_gb": max(peaks), "restore_plus_save_s": rs,
            "after": {"digest": digest, "probe_sha256": "p"}}


class Summary(unittest.TestCase):
    def test_median_max_and_profile_excluded(self):
        by = {11157: [run(11157, 10), run(11157, 30), run(11157, 12, peaks=(1, 9, 2), rs=400),
                      run(11157, 99, profiled=True)]}
        rows, growth, bad = S.summarise(by)
        r = rows[0]
        self.assertEqual((r["n"], r["s_per_year"], r["peak_gb"], r["restore_plus_save_s"]), (3, 12, 9, 100))
        self.assertIsNone(growth)
        self.assertEqual(bad, [])

    def test_replay_disagreement_fails(self):
        rows, growth, bad = S.summarise({9103: [run(9103, 5), run(9103, 5, digest="other")]})
        self.assertTrue(bad)

    def test_growth_projection(self):
        by = {11157: [run(11157, 10)], 13689: [run(13689, 10.4)]}
        rows, g, bad = S.summarise(by)
        self.assertEqual(g["delta"], 2532)
        self.assertAlmostEqual(g["bound"], 1.10 ** (2532 / 5000) - 1)
        self.assertAlmostEqual(g["projected_5000"], 1.04 ** (5000 / 2532) - 1)
        self.assertIn(": meets", S.fmt(rows, g, bad))
        rows, g, bad = S.summarise({11157: [run(11157, 10)], 13689: [run(13689, 10.6)]})
        self.assertIn("does not meet", S.fmt(rows, g, bad))


if __name__ == "__main__":
    unittest.main()
