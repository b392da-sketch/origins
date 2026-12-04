"""Gate G4a's code (Codex review 034): the planner's arms, the report's readings, and the records they rest on."""
import unittest

import numpy as np

from gates import g4, g4_report as R, plan


def _rec(**kw):
    """A minimal completed G4a record."""
    r = {"status": "completed", "world_seed": 1, "run_seed": 1, "arm": "", "seconds": 10.0, "record_seconds": 1.0,
         "end_year": 5000, "polity_firsts": {}, "first_village_year": None, "invariant_failures": 0}
    r.update(kw)
    return r


class Review034(unittest.TestCase):
    def setUp(self):
        self._g3 = R._g3
        R._g3 = lambda runs: ("| Check | Result | Evidence |\n|---|---|---|\n| 1. M0-M2 still hold | PASS | x |\n"
                              "| 7. Conflict has costs | — | none |\n| 11. Same rules | — | x |")

    def tearDown(self):
        R._g3 = self._g3

    def _report(self, recs):
        import tempfile, json
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        for i, r in enumerate(recs):
            (d / f"run_w{r['world_seed']}_s{r['run_seed']}_{i}.json").write_text(json.dumps(r))
        return R.report(d)

    def _row(self, txt, num):
        return next(l for l in txt.splitlines() if l.startswith(f"| {num}. "))

    def test_finding1_the_planner_launches_the_arms(self):
        p = plan._plan({"gate": "g4", "planets": "1-5", "seeds": "1-10", "arms": {"nopop": "1-4", "nocuration": "1-2"}})
        kinds = [j["kind"] for j in p["include"]]
        self.assertEqual(kinds.count("run"), 50)
        self.assertEqual(kinds.count("run_nopop"), 20)
        self.assertEqual(kinds.count("run_nocuration"), 10)
        self.assertEqual(set(g4.ARMS), {"nopop", "nocuration", "noprestige", "fourpartners"})
        sh = open("gates/run_job.sh").read()
        self.assertIn('FLAG="--arm ${KIND#run_}"', sh)
        self.assertIn('TAG="_${KIND#run_}"', sh)

    def test_finding2_one_dense_year_does_not_make_a_short_spell_persistent(self):
        spell = [0, 5, 100, 104, 5, 3, [[0, 10], [0, 10], [0, 10], [0, 10], [500, 9000]]]
        txt = self._report([_rec(disease_spells=[spell], diseases=[{"id": 0, "host": "cattle"}])])
        self.assertNotIn("| 10. Diseases from animals | PASS", txt)
        self.assertIn("— |", self._row(txt, 10))

    def test_finding3_soil_alone_does_not_pass_the_land(self):
        cells = [[c, True, 1 - c / 10, 0, 0.5, 0.5, 0.5, 1.0, 1 - c / 10, 20 + c, 0, 20 + c, 20 + c, None, 0, 800]
                 for c in range(10)]
        txt = self._report([_rec(land_cells=cells, land_events={"land_hunger": 1, "land_move": 1})])
        self.assertNotIn("| 9. The land answers back | PASS", txt)

    def test_finding4_an_unmeasured_earlier_check_is_not_a_pass(self):
        txt = self._report([_rec()])
        row = self._row(txt, 1)
        self.assertIn("| — |", row)
        self.assertIn("without a verdict: 7. Conflict has costs", row)

    def test_finding5_the_census_uses_what_invention_uses(self):
        from origins.sim import technology as T
        from origins.state import World
        from origins.worldgen import generate
        from origins import params as P
        w = World.new(1, 1, generate(1))
        live = w.living_bands()
        a = live[0]
        far = next(c for c in range(w.planet.n) if w.planet.land[c] and
                   np.linalg.norm(w.planet.grid.xyz[c] - w.planet.grid.xyz[a.cell]) > 0.5)
        b = live[1]
        b.cell = far
        w.bands_changed()
        ids = np.array([x.id for x in w.living_bands()])
        cells = np.array([x.cell for x in w.living_bands()])
        sizes = np.asarray(w.live_sizes(), float)
        pop = np.bincount(cells, weights=sizes, minlength=w.planet.n)
        before = T.connected_people(w, ids, cells, pop)
        w.trade_links = [[a.id, b.id]]
        old = P.TRADE
        P.TRADE = True
        try:
            after = T.connected_people(w, ids, cells, pop)
        finally:
            P.TRADE = old
        i, j = list(ids).index(a.id), list(ids).index(b.id)
        self.assertAlmostEqual(after[i] - before[i], P.TECH_TRADE_REACH * before[j], places=6)

    def test_finding5_the_knock_out_cannot_pass_on_a_negative_main_median(self):
        rows = []
        inv = []
        for k in range(60):                              # main: more connected, fewer inventions
            rows.append([0, k, 0, 100 + k, 0, 0.5, 3, 5, 0.0, True])
            inv += [[0, k, "x"]] * (60 - k)
        knock = [[0, k, 0, 100 + k, 0, 0.5, 3, 5, 0.0, True] for k in range(60)]
        kinv = [[0, k, "x"] for k in range(60) for _ in range(1 + (k % 3))]
        txt = self._report([_rec(census=rows, inventions_by_band=inv),
                            _rec(arm="nopop", census=knock, inventions_by_band=kinv)])
        self.assertNotIn("| 6. Knock-out: no population effect | PASS", txt)

    def test_finding6_lost_and_relearned_counts_as_learned(self):
        class W:
            events = [{"kind": "invention", "band": 1, "t": 0, "cell": 0, "data": {"technique": "pottery"}},
                      {"kind": "technique_lost", "band": 1, "t": 4, "cell": 0, "data": {"technique": "pottery"}},
                      {"kind": "invention", "band": 2, "t": 4, "cell": 5, "data": {"technique": "pottery"}},
                      {"kind": "technique_adopted", "band": 1, "t": 8, "cell": 0,
                       "data": {"technique": "pottery", "source": 2, "route": "trade"}}]
        hold, first, firsts = g4.transmission(W())
        self.assertEqual(hold[1]["pottery"], ["others", 1])
        self.assertEqual(first[0][4], 1)

    def test_finding6_loss_fifths_have_no_empty_bins(self):
        rows = [[0, k, 0, 1.0, 0, 0.5, 1, 5, 0.0, True] for k in range(48)]
        rows += [[0, 100 + k, 0, 1000.0, 0, 0.5, 1, 9, 0.0, True] for k in range(12)]
        losses = [[10, 100 + k, "x", True, 0] for k in range(12)]
        rates, rq, rk, nloss = R.loss_by_reach(_rec(census=rows, losses_by_band=losses))
        self.assertFalse(any(np.isnan(x) for x in rates))
        self.assertGreater(rq, 0)                         # losses where reach is high: the check must not pass

    def test_finding7_no_help_is_not_a_pass(self):
        fall = {g: {str(k): [5, 1.0 / (k + 1)] for k in range(6)} for g in ("fine_stone", "salt", "shell")}
        txt = self._report([_rec(goods_falloff=fall, help_by_year={})])
        self.assertNotIn("| 7. Trade follows supply and distance | PASS", txt)

    def test_finding9_absent_kinds_are_not_a_pass(self):
        txt = self._report([_rec(chains={"invention": [1, 1, 1]})])
        row = self._row(txt, 11)
        self.assertNotIn("| PASS |", row)
        self.assertIn("Never happened in any history", row)

    def test_finding10_a_current_save_keeps_its_m1_counts(self):
        from origins import persist
        from origins.state import World
        from origins.worldgen import generate
        w = World.new(1, 1, generate(1))
        w.diseases = [{"id": 0, "host": "wild"}]
        w.counts["ob_new_starts"] = 2
        w.counts["unattributed_ob_new_starts"] = 17
        w2 = persist.from_bytes(persist.to_bytes(w), w.planet)
        self.assertEqual(w2.counts.get("ob_new_starts"), 2)
        self.assertEqual(w2.counts.get("unattributed_ob_new_starts"), 17)
        self.assertEqual(persist.digest(w), persist.digest(w2))


if __name__ == "__main__":
    unittest.main()


class Review035(unittest.TestCase):
    """Codex review 035 (state and per-band arrays): findings reproduced, then fixed."""

    def _world(self, years=20):
        from origins import engine
        from origins.state import World
        from origins.worldgen import generate
        w = World.new(1, 1, generate(1))
        engine.step(w, 4 * years)
        return w

    def test_finding1_an_ended_group_does_not_erase_a_living_groups_needs(self):
        from origins.sim import bands, groups
        w = self._world()
        live = [b for b in w.living_bands() if b.mode != "group"]
        if len(live) < 2:
            self.skipTest("need two bands")
        last = max(live, key=lambda b: b.id)
        other = next(b for b in live if b.id != last.id)
        groups.fold(w, last)
        groups.fold(w, other)                            # the second band's group row comes after the last's
        ids, pos = w.live_index()
        before = groups.needs_and_work(w, pos, len(ids))
        G = w.groups
        G.F[other.group] = 0
        G.M[other.group] = 0
        bands.end_band(w, other, "test", log=False)
        ids, pos = w.live_index()
        after = groups.needs_and_work(w, pos, len(ids))
        i = list(ids).index(last.id)
        self.assertGreater(after[1][i], 0)
        self.assertFalse(G.active[other.group] if other.group >= 0 else False)

    def test_finding2_the_digest_sees_still_years_firsts_and_recent_events(self):
        from origins import persist
        w = self._world(5)
        b = w.living_bands()[0]
        d0 = persist.digest(w)
        w.still_years[b.id] += 25
        self.assertNotEqual(persist.digest(w), d0)
        d1 = persist.digest(w)
        w.tech_firsts = dict(getattr(w, "tech_firsts", {}), pottery=1)
        self.assertNotEqual(persist.digest(w), d1)
        # two worlds alike but for whom an earlier conquest moved, each followed by another event
        w1 = persist.from_bytes(persist.to_bytes(w), w.planet)
        w2 = persist.from_bytes(persist.to_bytes(w), w.planet)
        for x, moved in ((w1, [b.id]), (w2, [b.id, 5])):
            x.event("conquest", cell=b.cell, band=b.id, polity=1, moved=moved)
            x.event("note", cell=b.cell, band=b.id)
        self.assertNotEqual(persist.digest(w1), persist.digest(w2))

    def test_finding3_an_empty_trade_attempt_is_no_contact(self):
        import inspect
        from origins.sim import traders
        src = inspect.getsource(traders.yearly)
        self.assertIn("if _carry(", src)
        self.assertIn("return False", inspect.getsource(traders._carry))

    def test_finding4_captives_and_spouses_bring_their_immunity(self):
        import inspect
        from origins.sim import conflict, demography
        self.assertIn("disease.combine(w, t, b, caps)", inspect.getsource(conflict))
        self.assertIn("disease.combine(w, w.bands[src], w.bands[dst], movers)", inspect.getsource(demography))

    def test_finding5_a_merger_cannot_make_up_a_dependence(self):
        from origins.sim import technology as T
        from origins import params as P
        w = self._world(5)
        live = w.living_bands()
        a, b = live[0], live[1]
        T._prev_arrays(w)
        k = T.INDEX["copper_working"]
        w.tech_prev_prac[a.id, k] = True                 # a practised copper working on local copper
        w.tech_prev_dep[a.id, k] = False
        w.tech_prev_mats[b.id, T.MATERIALS.index("copper")] = True   # b had traded copper, never practised
        T.combine(w, b, a, "merge", 30)
        self.assertFalse(w.tech_prev_dep[a.id, k])

    def test_finding6_consolidation_keeps_receipts_and_herding_history(self):
        from origins.sim import bands
        w = self._world(5)
        a, b = w.living_bands()[0], w.living_bands()[1]
        from origins.sim import trade
        trade._trade_in_size(w)
        w.trade_in[b.id] = 3.0
        w.herder_since[b.id] = 40
        w.herder_since[a.id] = -1
        bands.carry(w, b, a, "combined", 10)
        self.assertEqual(float(w.trade_in[a.id]), 3.0)
        self.assertEqual(int(w.herder_since[a.id]), 40)

    def test_finding7_unfolding_keeps_a_single_womans_pregnancy(self):
        from origins.sim import groups
        w = self._world(1)
        b = next(x for x in w.living_bands() if x.mode != "group")
        groups.fold(w, b)
        G = w.groups
        G.F[b.group] = 0
        G.M[b.group] = 0
        G.F[b.group, 25] = 1
        G.preg[b.group] = 0
        G.preg[b.group, 0] = 1
        ids = groups.unfold(w, b)
        self.assertEqual(len(ids), 1)
        self.assertGreaterEqual(int(w.people.preg_due[ids[0]]), 0)


class Review036(unittest.TestCase):
    """Codex review 036 (interactions and invariants): findings reproduced, then fixed."""

    def _world(self, years=5):
        from origins import engine
        from origins.state import World
        from origins.worldgen import generate
        w = World.new(1, 1, generate(1))
        engine.step(w, 4 * years)
        return w

    def test_finding1_a_world_and_probes_from_different_checkpoints_are_refused(self):
        import json, tempfile
        from pathlib import Path
        from origins import persist
        from gates import g2
        w = self._world(2)
        ck = Path(tempfile.mkdtemp())
        cp, meta = ck / "w1_s1.zip", ck / "w1_s1.json"
        g2.save_planet(cp, w.planet)
        persist.to_file(w, cp, fast=True)
        meta.write_text(json.dumps({"t": int(w.t) - 4, "seconds": 1.0, "year": w.year - 1, "probe": g2.new_probe()}))
        old_out = g4.OUT
        g4.OUT = ck / "out"
        try:
            with self.assertRaises(RuntimeError):
                g4.worker([(1, 1)], 1e9, ck, "")
        finally:
            g4.OUT = old_out

    def test_finding2_cycles_and_unknown_references_do_not_resolve(self):
        from origins import explain
        w = self._world(1)
        e = w.event("note", cell=0, band=w.living_bands()[0].id)
        w.events[e]["causes"].append({"event": e}) if isinstance(w.events[e]["causes"], list) else None
        if {"event": e} in w.events[e]["causes"]:
            self.assertFalse(explain.resolvable(w, {"event": e}))
        e2 = w.event("note", cell=0, band=w.living_bands()[0].id, causes=[{"event": len(w.events)}])
        e3 = w.event("note", cell=0, band=w.living_bands()[0].id, causes=[{"event": e2}])
        w.events[e2]["causes"][0]["event"] = e3 if isinstance(w.events[e2]["causes"], list) else None
        if w.events[e2]["causes"][0]["event"] == e3:
            self.assertFalse(explain.resolvable(w, {"event": e3}))
        self.assertFalse(explain.resolvable(w, {"bogus": 123}))

    def test_finding2_shared_good_references_do_not_change_answers_by_order(self):
        from origins import explain
        w = self._world(5)
        refs = [{"event": i} for i in range(len(w.events) - 1, 0, -max(1, len(w.events) // 30))]
        a = [explain.resolvable(w, r, good=set()) for r in refs]
        g = set()
        b = [explain.resolvable(w, r, good=g) for r in refs]
        g = set()
        c = [explain.resolvable(w, r, good=g) for r in refs[::-1]][::-1]
        self.assertEqual(a, b)
        self.assertEqual(a, c)

    def test_finding3_fractional_men_and_negative_treasury_are_caught(self):
        from origins.sim import observe, groups
        w = self._world(2)
        b = next(x for x in w.living_bands() if x.mode != "group")
        groups.fold(w, b)
        w._goods_check = None
        observe.begin_tick(w) if hasattr(observe, "begin_tick") else None
        n0 = len(w.invariant_failures)
        G = w.groups
        a = int(np.nonzero(G.M[b.group])[0][0])
        G.M[b.group, a] -= 0.25
        observe.end_tick(w)
        self.assertGreater(len(w.invariant_failures), n0)
        from origins.sim import trade
        if getattr(w, "treasury", None) is not None and w.treasury.size:
            n1 = len(w.invariant_failures)
            trade.check_begin(w)
            w.treasury.flat[0] -= 1.0
            w.goods[w.living_bands()[0].id, 0] += 1.0
            trade.check_end(w)
            self.assertGreater(len(w.invariant_failures), n1)

    def test_finding4_a_return_load_names_its_giver(self):
        import inspect
        from origins.sim import traders
        self.assertIn('cz = [{"band": src}]', inspect.getsource(traders._carry))

    def test_finding5_g1s_replay_steps_and_probes_both_worlds_alike(self):
        import inspect
        from gates import g1
        src = inspect.getsource(g1.worker)
        self.assertIn("probe_year(twin, twin_pr)", src)
        self.assertNotIn("engine.step(twin, 40)", src)

    def test_finding6_the_census_changes_nothing(self):
        from origins import persist
        w = self._world(3)
        w.trade_in = None
        w.t = 100 * 4                                    # a census year (the world is otherwise as it was)
        self.assertEqual(w.year % g4.CENSUS_YEARS, 0)
        d0 = persist.digest(w)
        pr = {}
        g4.census(w, pr)
        self.assertTrue(pr.get("census"))
        self.assertEqual(persist.digest(w), d0)


class Review037(unittest.TestCase):
    """Codex review 037: an unfinished history must not leave the denominator unseen; the report parses once; the
    disease registry and the polity log say when they saturate. (Findings 2 and 4: tests/test_disease.py.)"""

    def _dir(self, recs, req):
        import json
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        for r in recs:
            arm = f"_{r['arm']}" if r.get("arm") else ""
            (d / f"run_w{r['world_seed']}_s{r['run_seed']}{arm}.json").write_text(json.dumps(r))
        if req is not None:
            (d / "request.json").write_text(json.dumps(req))
        return d

    def test_finding1_a_missing_or_unfinished_history_marks_the_gate_incomplete(self):
        req = {"gate": "g4", "planets": "1", "seeds": "1-2", "arms": {"nopop": "1"}}
        d = self._dir([{"status": "incomplete", "world_seed": 1, "run_seed": 2, "arm": None, "year": 9000}], req)
        exp, missing, inc = R.roster(d, R._load(d))
        self.assertEqual(exp, ["w1_s1", "w1_s1_nopop", "w1_s2"])
        self.assertEqual(missing, exp)
        self.assertEqual(inc, ["w1_s2"])
        txt = R.report(d)
        self.assertIn("GATE INCOMPLETE: 3 of 3", txt)
        self.assertTrue(R.INCOMPLETE["flag"])

    def test_finding1_the_last_stage_records_an_unfinished_history(self):
        import os
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        t = Path(tempfile.mkdtemp())
        (t / "req.json").write_text('{"gate": "g4", "label": "t", "planets": "1", "seeds": "1"}')
        root = Path(__file__).resolve().parents[1]
        shutil.rmtree(root / "out", ignore_errors=True)
        env = dict(os.environ, FINAL_STAGE="1", BUDGET="1", CKPT=str(t / "ck"))
        p = subprocess.run(["gates/run_job.sh", str(t / "req.json"), "run", "1:1"], cwd=root, env=env,
                           capture_output=True, text=True)
        try:
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("INCOMPLETE", p.stdout)
            self.assertIn('"status": "incomplete"', (root / "out" / "run_w1_s1.json").read_text())
            self.assertTrue((t / "ck" / "w1_s1.zip").exists())      # kept for the ckpt5 artifact
        finally:
            shutil.rmtree(root / "out", ignore_errors=True)
            shutil.rmtree(t, ignore_errors=True)

    def test_finding3_g3_and_g2_read_the_records_given_without_g4_fields(self):
        import inspect
        from gates import g3_report
        seen = {}
        orig = g3_report.report

        def spy(out, records=None):
            seen["out"], seen["keys"] = out, set().union(*(r.keys() for r in records)) if records else set()
            return ""
        g3_report.report = spy
        try:
            R._g3([{"world_seed": 1, "run_seed": 1, "census": [1], "chains": [], "polity_log": []}])
        finally:
            g3_report.report = orig
        self.assertIsNone(seen["out"])
        self.assertNotIn("census", seen["keys"])
        self.assertIn("polity_log", seen["keys"])
        self.assertIn("records=", inspect.getsource(g3_report.report).split("from gates.g2_report")[1][:200])

    def test_polity_log_coverage_is_recorded(self):
        import inspect
        from gates import g3
        self.assertIn("polity_log_coverage", inspect.getsource(g3.finish))
        self.assertIn("polity log was cut", inspect.getsource(R.report))

    def test_finding2_spells_counted_from_the_array_match_the_old_pass(self):
        from gates import g3
        from origins.sim import disease as dz
        rng = np.random.default_rng(5)
        rows = []
        for i in range(3000):
            rows.append([int(rng.integers(0, 60)), int(rng.integers(0, 3)), int(rng.integers(0, 4)),
                         int(rng.choice([0, 1, 2, 3, 3, 3, 3])), -1, -1, 200, .4, 1, 1, 1, 1, 1, 1,
                         int(rng.choice([0, 150])), int(rng.choice([100, 6000])), int(rng.integers(0, 5))])
        # the old pass (before review 037), year pairs kept
        old, open_ = [], {}
        for r in sorted(rows, key=lambda r: (r[1], r[2], r[0])):
            k, sp = (r[1], r[2]), open_.get((r[1], r[2]))
            if sp is not None and r[0] == sp[3] + 1 and r[3] == 3:
                sp[3] = r[0]; sp[4] += 1; sp[5] += r[16]; sp[6].append([r[14], r[15]])   # noqa: E702
            else:
                if sp is not None:
                    old.append(sp)
                open_[k] = [r[1], r[2], r[0], r[0], 1, r[16], [[r[14], r[15]]]]
        old += list(open_.values())
        want = sorted([s[:6] + [sum(1 for h, a in s[6] if h >= 100 and a >= 5000), s[6][0][1]] for s in old])

        got = sorted(g3.disease_spells(dz.RowLog(rows).array(), 3, dz.LOG_DEATHS))
        self.assertEqual(got, want)


from pathlib import Path                                               # noqa: E402
from origins.state import World                                        # noqa: E402
from origins.worldgen import generate                                  # noqa: E402


class Review046(unittest.TestCase):
    """Codex review 046 (second pre-gate review, part 1): each test failed on main 8ec0a29."""

    def test_1_a_history_ending_in_its_last_funded_year_is_finished_not_checkpointed(self):
        import tempfile
        from gates import g3, g4
        d = Path(tempfile.mkdtemp())
        out, done = g4.OUT, g3.done
        calls = {"n": 0}

        def ends_after_one_year(w):
            calls["n"] += 1
            return calls["n"] > 1
        g4.OUT, g3.done = d / "out", ends_after_one_year
        try:
            g4.worker([(1, 1)], 0.0, d, "")                 # no time at all: the budget is already spent
        finally:
            g4.OUT, g3.done = out, done
        self.assertTrue((d / "out" / "run_w1_s1.json").exists())
        self.assertFalse((d / "w1_s1.zip").exists())

    def test_2_a_record_is_built_after_extinction(self):
        import tempfile
        from origins import engine
        from origins.sim import bands
        from gates import g0, g2, g4
        w = World.new(1, 1, g0._planet(1))
        engine.step(w, 8)
        w.people.alive[:] = False
        w.people_changed()
        for b in list(w.living_bands()):
            bands.end_band(w, b, "test", log=False)
        out = g4.OUT
        g4.OUT = Path(tempfile.mkdtemp())
        try:
            g4.finish(w, 1, 1, 0.0, g2.new_probe(), "_x")
            self.assertTrue((g4.OUT / "run_w1_s1_x.json").exists())
        finally:
            g4.OUT = out

    def test_3_provenance_follows_silent_splits_and_recoveries(self):
        from origins.sim import technology as T
        from gates import g0, g4
        w = World.new(1, 1, g0._planet(1))
        a = w.living_bands()[0]
        t0 = T.KEYS[0]
        w.event("invention", cell=a.cell, band=a.id, technique=t0, causes=[{"note": "x"}])
        w.t += 1
        nb = w.new_band(a.cell, parent=a.id)                 # a group's split: no fission event
        w.t += 1
        w.event("technique_lost", cell=nb.cell, band=nb.id, technique=t0, causes=[{"note": "x"}])
        w.event("technique_recovered", cell=nb.cell, band=nb.id, technique=t0, causes=[{"note": "x"}])
        w.t += 1
        c = next(b for b in w.living_bands() if b.id not in (a.id, nb.id))
        w.event("technique_adopted", cell=c.cell, band=c.id, technique=t0, source=nb.id, causes=[{"note": "x"}])
        hold, first, _ = g4.transmission(w)
        self.assertEqual(hold[nb.id][t0], ["own", 0])        # (none before: the split left no record)
        self.assertEqual([r[4] for r in first if r[1] == c.id], [1])

    def test_4_checks_need_their_evidence(self):
        # check 7: four distances per good leave it unmeasured (undefined, not failed); one good alone is not enough
        four = {"goods_sources": ["fine_stone", "salt", "shell"],
                "goods_falloff": {g: {str(k): [3, 1.0 / (k + 1)] for k in range(4)} for g in ("fine_stone", "salt", "shell")}}
        self.assertIsNone(R.goods_flag(four))                   # (FAIL before)
        stone = {"goods_sources": ["fine_stone", "salt", "shell"],
                 "goods_falloff": {"fine_stone": {str(j): [3, 1.0 / (j + 1)] for j in range(6)}}}
        self.assertIsNone(R.goods_flag(stone))                  # (PASS before)
        stone["goods_sources"] = ["fine_stone"]                 # a planet with only fine stone's source
        self.assertTrue(R.goods_flag(stone))
        # check 9: one dry irrigated cell leaves the history unmeasured
        cells = [[i, 1, 1.0, 0.0, 1.0 - i * 0.05, 1.0, 0.5, 1.0, 1.0 - 0.02 * i, 20 + i, 0, 0, 0, None, 0, 800]
                 for i in range(12)]
        cells += [[100 + i, 1, 1.0, 0.0, 1.0 - i * 0.05, 1.0, 0.5, None, None, 0, 0, 0, 0, 0.1 * i, 20 + i, 800]
                  for i in range(12)]
        ev = {"land_hunger": 1, "land_move": 1}
        self.assertTrue(R.land_flag({"land_cells": cells, "land_events": ev}))
        one_dry = cells + [[500, 1, 1.0, 0.0, 1.0, 1.0, 0.5, None, None, 0, 5, 0, 0, None, 0, 300]]
        self.assertIsNone(R.land_flag({"land_cells": one_dry, "land_events": ev}))   # (PASS before)

    def test_5_one_record_per_requested_history(self):
        from gates import g4_report as R
        a = {"status": "completed", "world_seed": 1, "run_seed": 1}
        b = {"status": "completed", "world_seed": 2, "run_seed": 1}
        keep, dup, extra = R.select([a, dict(a), b, {"status": "completed", "world_seed": 9, "run_seed": 9}],
                                    {"w1_s1", "w2_s1"})
        self.assertEqual(dup, ["w1_s1"])
        self.assertEqual(extra, ["w9_s9"])
        self.assertEqual([R._ident(r) for r in keep], ["w2_s1"])
        root = Path(__file__).resolve().parent.parent      # the report job's shell (gates/report_job.sh since the
        wf = (root / ".github" / "workflows" / "gate.yml").read_text() + (root / "gates" / "report_job.sh").read_text()
        self.assertIn("uniq -d", wf)                           # recheck of review 049)

    def test_6_a_polity_keeps_its_whole_life_when_the_log_is_cut(self):
        from origins import persist
        from origins.sim import polity
        g = polity.PolityLog()
        g.limit = 3
        for y in (10, 60, 70, 80):
            g.append([y, 1, 3, 100, 1, 1.0, 2.0, 0, 2, 5, 2, 1])
        del g[:-3]
        life = {r[0]: r for r in g.lifetimes()}
        self.assertEqual(life[1][1:4], [10, 80, 4])          # (60 to 80 before)
        self.assertTrue(life[1][5])
        w = World.new(1, 1, generate(1))
        w.polity_log = g
        w2 = persist.from_bytes(persist.to_bytes(w), w.planet)
        self.assertEqual(w2.polity_log.lifetimes(), g.lifetimes())

    def test_7_results_not_published_fail_the_job(self):
        import os
        import subprocess
        import tempfile
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "git"), "w") as f:
            f.write('#!/bin/sh\ncase "$1" in push) exit 1;; *) exit 0;; esac\n')
        os.chmod(os.path.join(d, "git"), 0o755)
        sh = Path(__file__).resolve().parent.parent / "gates" / "push_results.sh"
        r = subprocess.run(["bash", str(sh)], env={**os.environ, "PATH": d + os.pathsep + os.environ["PATH"]},
                           capture_output=True, cwd=d)
        self.assertEqual(r.returncode, 1)
        root = Path(__file__).resolve().parent.parent
        wf = (root / ".github" / "workflows" / "gate.yml").read_text() + (root / "gates" / "report_job.sh").read_text()
        self.assertIn("push_results.sh || RC=5", wf)


class Review046Recheck(unittest.TestCase):
    """Codex's recheck of review 046: findings 2-4, each failing on main fd455ad."""
    setUp, tearDown, _report, _row = Review034.setUp, Review034.tearDown, Review034._report, Review034._row

    def test_2_a_split_takes_the_mothers_records_before_her_losses_in_the_same_tick(self):
        from origins.sim import technology as T
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        a = w.living_bands()[0]
        t0 = T.KEYS[0]
        w.event("invention", cell=a.cell, band=a.id, technique=t0, causes=[{"note": "x"}])
        w.t += 1
        nb = w.new_band(a.cell, parent=a.id)                  # a group's split (fission phase) ...
        w.event("technique_lost", cell=a.cell, band=a.id, technique=t0, causes=[{"note": "x"}])   # ... then a loss
        w.t += 1
        c = next(b for b in w.living_bands() if b.id not in (a.id, nb.id))
        w.event("technique_adopted", cell=c.cell, band=c.id, technique=t0, source=nb.id, causes=[{"note": "x"}])
        hold, first, _ = g4.transmission(w)
        self.assertEqual(hold[nb.id][t0], ["own", 0])
        self.assertEqual([r[4] for r in first if r[1] == c.id], [1])  # (None before)

    def _disease(self, spells, contact):
        rows = []
        if contact:
            for _ in range(3):          # never met: 1 death a person; met: 0.1
                rows.append([0, 0, 0, 2, 0, 30, 0, 0, 100, 100, 100, 10, 0, 0, 0, 0, 0])
        return _rec(world_seed=len(spells), disease_spells=spells, diseases=[{"id": 0, "year": 0, "host": "livestock"}],
                    disease_log_fields=list(range(17)), disease_log=rows, end_year=1000)

    def test_3_each_spell_comparison_needs_its_own_evidence(self):
        persistent_dense = [0, 1, 10, 40, 31, 5, 31, 6000]
        short_small = [0, 2, 100, 102, 3, 1, 0, 100]
        short_large = [0, 3, 200, 202, 3, 1, 0, 9000]
        recs = [self._disease([persistent_dense, short_small], True)]
        recs += [dict(self._disease([short_large], k == 0), world_seed=10 + k) for k in range(2)]
        row = self._row(self._report(recs), 10)
        self.assertNotIn("| PASS |", row)                          # (PASS before: spells "in 3 of 3")
        self.assertIn("persistent spells in 1", row)

    def test_4_an_unrequested_duplicate_does_not_make_the_gate_incomplete(self):
        import json
        import tempfile
        d = Path(tempfile.mkdtemp())
        for k in (1, 2, 3):
            (d / f"run_w{k}_s1.json").write_text(json.dumps(_rec(world_seed=k)))
        for name in ("run_w5_s1.json", "run_w5_s1_copy.json"):
            (d / name).write_text(json.dumps(_rec(world_seed=5)))
        (d / "request.json").write_text(json.dumps({"gate": "g4", "planets": "1-3", "seeds": "1", "per_job": 1}))
        txt = R.report(d)
        self.assertNotIn("GATE INCOMPLETE", txt)                    # (incomplete before, naming w5_s1)
        self.assertIn("Not in the request, left out:** w5_s1", txt)


class Review046Recheck1(unittest.TestCase):
    """Codex's recheck of review 046, finding 1: a cut polity log changed G3 check 4 and the tenure bins."""

    def test_the_log_keeps_whole_planet4_histories(self):
        from origins.sim import polity
        self.assertGreaterEqual(polity.PolityLog.LIMIT, 20_000_000)   # pilot 9 cut it at 3,000,000 by year 9,790

    def test_a_cut_log_leaves_collapse_and_recovery_unmeasured(self):
        import json
        from gates import g3_report
        recs = Path(__file__).resolve().parent / "fixtures" / "g4_small_record.json"
        r = json.loads(recs.read_text())
        rows = [[y, 1, 10, 100, 1, 1.0, 2.0, 0, 2, 5, 1, 0] for y in range(10, 70, 10)]
        rows += [[70, 1, 2, 30, 1, 1.0, 2.0, 0, 2, 5, 1, 0], [180, 2, 1, 75, 1, 1.0, 2.0, 0, 2, 5, 1, 0]]
        base = dict(r, first_village_year=0, completed_years=1200, polity_firsts={"simple chiefdom": 5},
                    farm_share_end=0.9)
        row4 = lambda recs_: next(l for l in g3_report.report(None, records=recs_).splitlines()   # noqa: E731
                                  if l.startswith("| 4."))
        whole = row4([dict(base, polity_log=rows, polity_log_coverage={"rows": 8, "truncated": False, "from_year": 10})])
        cut = row4([dict(base, polity_log=rows[-2:], polity_log_coverage={"rows": 2, "truncated": True,
                                                                           "from_year": 70})])
        self.assertIn("NOT MEASURED", cut)                  # (FAIL before: no collapse seen in the cut rows)
        self.assertNotIn("| FAIL |", cut)
        self.assertNotIn("NOT MEASURED", whole)


class Review046Recheck2(unittest.TestCase):
    """Codex's second recheck of review 046: each test failed on main 6a27d96."""

    def test_1_a_daughter_takes_what_her_mother_learned_earlier_in_the_same_tick(self):
        from origins.sim import technology as T
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        bs = w.living_bands()
        src, mother = bs[0], bs[1]
        t0 = T.KEYS[0]
        w.event("invention", cell=src.cell, band=src.id, technique=t0, causes=[{"note": "x"}])
        w.t += 1
        # in one tick: the mother learns from migrants, then splits (a group's split: no event)
        w.event("technique_adopted", cell=mother.cell, band=mother.id, technique=t0, source=src.id,
                route="migrants", causes=[{"note": "x"}])
        nb = w.new_band(mother.cell, parent=mother.id)
        w.t += 1
        c = next(b for b in w.living_bands() if b.id not in (src.id, mother.id, nb.id))
        w.event("technique_adopted", cell=c.cell, band=c.id, technique=t0, source=nb.id, causes=[{"note": "x"}])
        hold, first, _ = g4.transmission(w)
        self.assertEqual(hold[nb.id][t0], ["others", 1])
        self.assertEqual([r[4] for r in first if r[1] == c.id], [2])     # (None before)

    def test_2_a_log_cut_under_an_earlier_limit_is_reported_cut(self):
        from origins import persist
        from origins.sim import polity
        from gates import g2, g3
        w = World.new(1, 1, generate(1))
        g = polity.PolityLog()
        g.limit = 2
        for y in (10, 20, 30, 40):
            g.append([y, 1, 3, 100, 1, 1.0, 2.0, 0, 2, 5, 1, 0])
        del g[:-2]
        w.polity_log = g
        w2 = persist.from_bytes(persist.to_bytes(w), w.planet)          # restored under today's limit
        self.assertGreater(w2.polity_log.limit, 2)
        rec = g3.finish(w2, 1, 1, 0.0, g2.new_probe(), True, write=False)
        self.assertTrue(rec["polity_log_coverage"]["truncated"])         # (False before)
        self.assertEqual(rec["polity_log_coverage"]["from_year"], 30)

    def test_bands_saved_before_the_new_field_load(self):
        from origins.state import Bands
        B = Bands()
        d = {"packed": np.array([True]), "trail": np.zeros((1, 3, 2), np.int64), "trail_n": np.zeros(1, np.int8)}
        d.update({"c_" + k: np.zeros(1, dtype=v.dtype) for k, v in B.col.items() if k != "founded_ev"})
        d.update({"s_" + k: np.zeros(1, np.int32) for k in B.code})
        B.load_arrays(d, [""])
        self.assertEqual(B[0].founded_ev, -1)


class Review047(unittest.TestCase):
    """Codex review 047 (second pre-gate review, part 2): each test failed on main c5f4801."""

    def test_1_a_checkpoint_from_another_history_is_not_continued(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 2, g0._planet(1))                  # seed 2 ...
        w.label = ""
        engine.step(w, 4)
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))  # ... under seed 1's name, with a matching sidecar
        (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": g2.new_probe()}))
        real = engine.step

        def stop(*_):
            raise AssertionError("continued another history")
        engine.step = stop
        try:
            with self.assertRaises(RuntimeError):
                g4.worker([(1, 1)], 60, d, "")
        finally:
            engine.step = real

    def test_2_a_failed_sidecar_write_keeps_the_last_pair(self):
        import json
        import tempfile
        from origins import persist
        from gates import g0, g2, g3, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))
        w.label = ""
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
        pr = g2.new_probe()                              # its stages as current code records them
        pr["stage_envs"] = [{**g0._env(), "from_year": int(w.year), "params": g4._params_digest()}]
        side = {"t": int(w.t), "seconds": 0.0, "probe": pr, "archive_sha256": g4._sha256(d / "w1_s1.zip")}
        (d / "w1_s1.json").write_text(json.dumps(side))
        before = ((d / "w1_s1.zip").read_bytes(), (d / "w1_s1.json").read_text())
        real = Path.write_text

        def full(self_, *a, **k):
            if self_.suffix == ".jtmp":
                raise OSError(28, "No space left on device")
            return real(self_, *a, **k)
        Path.write_text = full
        done = g3.done
        g3.done = lambda w_: False
        try:
            with self.assertRaises(OSError):
                g4.worker([(1, 1)], 0.0, d, "")
        finally:
            Path.write_text, g3.done = real, done
        self.assertEqual(((d / "w1_s1.zip").read_bytes(), (d / "w1_s1.json").read_text()), before)
        self.assertEqual(sorted(p.name for p in d.iterdir() if p.suffix in (".tmp", ".jtmp")), [])

    def test_3_a_failed_growth_leaves_the_people_table_whole(self):
        import errno
        from origins import spill
        from origins.state import People, FIELDS
        p = People(4)
        p.add_many(4)
        real, calls = spill.regrow, {"n": 0}

        def fail_second(old, cap, fill=0):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError(errno.ENOSPC, "no space")
            return real(old, cap, fill)
        spill.regrow = fail_second
        try:
            with self.assertRaises(OSError):
                p.add_many(1)
        finally:
            spill.regrow = real
        self.assertEqual({len(getattr(p, f)) for f in FIELDS}, {4})       # (8 and 4 before)
        self.assertEqual(p.n, 4)
        ids = p.add_many(1)
        p.sex[ids] = 1                                                    # (IndexError before)

    def test_4_restoring_the_polity_log_holds_one_decoded_array_at_a_time(self):
        import weakref
        from origins.sim import minorlog, polity
        refs, alive_when_read = [], []

        def give(shape, dtype):
            def f():
                alive_when_read.append(sum(r() is not None for r in refs))   # decoded arrays held at this read
                x = np.zeros(shape, dtype)
                refs.append(weakref.ref(x))
                return x
            return f
        g = polity.PolityLog.from_arrays(give((1000, 10), np.int64), give((1000, 2), np.float64))
        self.assertEqual(len(g), 1000)
        self.assertEqual(alive_when_read, [0, 0])           # (the whole-number bank still held before: [0, 1])
        a = np.arange(400_000, dtype=np.int32)
        self.assertTrue(np.shares_memory(minorlog._whole(a, "x"), a))    # (a second 1.6 MB bank before)


class Review046Recheck3(unittest.TestCase):
    """Codex's third recheck of review 046: older checkpoints (each failed on main e79f10e)."""

    def test_1_an_old_mothers_split_comes_before_her_new_daughters(self):
        from origins.sim import technology as T
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        bs = w.living_bands()
        a = bs[0]
        t0 = T.KEYS[0]
        w.event("invention", cell=a.cell, band=a.id, technique=t0, causes=[{"note": "x"}])
        w.t = 9
        old = w.new_band(a.cell, parent=a.id)
        old.founded_ev = -1                               # founded before 3 December 2026: no place recorded
        w.t = 10
        nb = w.new_band(old.cell, parent=old.id)          # her daughter, placed, with no event between
        w.t = 11
        c = next(b for b in w.living_bands() if b.id not in (a.id, old.id, nb.id))
        w.event("technique_adopted", cell=c.cell, band=c.id, technique=t0, source=nb.id, causes=[{"note": "x"}])
        hold, first, _ = g4.transmission(w)
        self.assertEqual(hold[nb.id][t0], ["own", 0])
        self.assertEqual([r[4] for r in first if r[1] == c.id], [1])     # (None before)

    def test_2_a_log_cut_before_folding_is_seen_from_the_polities(self):
        from origins.sim import polity
        from gates import g3
        w = World.new(1, 1, generate(1))
        g = polity.PolityLog()
        for y in (70, 180):
            g.append([y, 1, 3, 100, 1, 1.0, 2.0, 0, 2, 5, 1, 0])
        w.polity_log = g                                  # rows from year 70 on, nothing folded ...
        w.t = 200 * 4
        w.polities[1] = polity.Polity(1, w.living_bands()[0].id, 10 * 4, "x")   # ... but alive from year 10
        self.assertTrue(g3._cut_before(w, g))
        w.polities[1].founded = 65 * 4                    # founded at 65: the log may be whole
        self.assertFalse(g3._cut_before(w, g))


class Review047Recheck(unittest.TestCase):
    """Codex's recheck of review 047 (each failed on main cf8e0bc)."""

    def test_1_an_archive_of_another_arm_is_not_continued(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))
        w.label = "nopop"                                 # a knockout's archive ...
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
        (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "ws": 1, "rs": 1, "arm": "",
                                                    "probe": g2.new_probe()}))   # ... beside a main sidecar
        real = engine.step

        def stop(*_):
            raise AssertionError("continued another arm's archive")
        engine.step = stop
        try:
            with self.assertRaises(RuntimeError):
                g4.worker([(1, 1)], 60, d, "")
            pr = g2.new_probe()
            pr["arm"] = "nopop"                           # a main job whose probe says nopop
            w.label = ""
            (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
            (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "arm": "", "probe": pr}))
            with self.assertRaises(RuntimeError):
                g4.worker([(1, 1)], 60, d, "")
        finally:
            engine.step = real

    def test_2_a_failed_growth_gives_its_disk_back(self):
        import errno
        from origins import spill
        from origins.state import People, FIELDS
        old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096
        try:
            p = People(8192)
            p.add_many(8192)
            first = next(iter(FIELDS))
            col = getattr(p, first)
            before = spill.reserved_bytes(col) if spill.is_spilled(col) else None
            real, calls = spill.regrow, {"n": 0}

            def fail_second(o, cap, fill=0):
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError(errno.ENOSPC, "no space")
                return real(o, cap, fill)
            spill.regrow = fail_second
            try:
                with self.assertRaises(OSError):
                    p.add_many(1)
            finally:
                spill.regrow = real
            if before is not None:
                self.assertEqual(spill.reserved_bytes(getattr(p, first)), before)   # (doubled before)
            p.add_many(1)
            if before is not None:
                self.assertTrue(spill.same_file(getattr(p, first), col))           # grown in place on retry
        finally:
            spill.SPILL_MIN = old


class Review048(unittest.TestCase):
    """Codex review 048 (second pre-gate review, part 3): each failed on main 6e85302."""

    def test_1_a_group_split_traces_to_its_parent(self):
        from origins import explain
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        a = w.living_bands()[0]
        w.t = 8
        nb = w.new_band(a.cell, parent=a.id)
        d = explain.describe(w, {"band": nb.id})
        self.assertIn({"band": a.id}, d["causes"])           # (event 0, the world's founding, before)

    def test_2_the_fingerprint_sees_the_simulations_own_shapes_and_settings_must_match(self):
        import inspect
        from origins import persist
        src = inspect.getsource(persist.arithmetic)
        self.assertIn("np.linalg.svd", src)
        self.assertIn("ga[:, sel]", src)
        with self.assertRaises(RuntimeError):
            g4._same_arithmetic([{"arith": "a", "numeric": {"OPENBLAS_CORETYPE": "Haswell"}, "from_year": 0}],
                                {"arith": "a", "numeric": {"OPENBLAS_CORETYPE": "SkylakeX"}}, "w1 s1")

    def test_3_goods_left_on_a_released_row_fail_the_invariants(self):
        from origins.sim import bands
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        from origins import engine
        engine.step(w, 1)
        b = w.living_bands()[-1]
        bands.end_band(w, b, "test", log=False)
        w.goods[b.id] = 0
        w.goods[b.id, 0] = 8.0                              # left on the row awaiting release
        n0 = len(w.invariant_failures)
        bands.sweep_rows(w)
        self.assertGreater(len(w.invariant_failures), n0)  # (nothing before)

    def test_4_a_run_with_no_gift_goods_records_partnerships(self):
        from origins import params as P, engine
        from gates import g0
        old = P.GIFT_GOODS
        P.GIFT_GOODS = ()
        try:
            w = World.new(1, 1, g0._planet(1))               # (AssertionError at the first partnership before)
            engine.step(w, 8)
        finally:
            P.GIFT_GOODS = old


class Rechecks049(unittest.TestCase):
    """Codex's rechecks 046 (4th), 047 (2nd), 048 (1st): each failed on main ab5e56d."""

    def test_048_1_a_group_split_is_not_given_a_reason_that_was_not_recorded(self):
        from origins import explain
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        a = w.living_bands()[0]
        w.t = 8
        nb = w.new_band(a.cell, parent=a.id)
        note = explain.describe(w, {"band": nb.id})["causes"][0]["note"]
        self.assertNotIn("as part of a people grown too large", note)   # (said so of a food-stress split before)
        self.assertIn("not recorded", note)

    def test_048_2_and_3_settings_from_the_archive_and_fingerprints_of_another_recipe(self):
        import os
        from origins import persist
        w = World.new(1, 1, generate(1))
        data = persist.to_bytes(w)
        key = "OPENBLAS_CORETYPE"
        old = os.environ.get(key)
        os.environ[key] = "Sandybridge-test"               # restored under other settings, same fingerprint
        try:
            self.assertIn("other arithmetic settings", persist.from_bytes(data, w.planet).load_warning)
        finally:
            os.environ.pop(key) if old is None else os.environ.__setitem__(key, old)
        mine = persist.arithmetic()
        persist._ARITH[:] = ["0123456789abcdef"]           # an archive of the old recipe ...
        rec = persist.ARITH_RECIPE
        persist.ARITH_RECIPE = 1
        try:
            old_data = persist.to_bytes(w)
        finally:
            persist._ARITH[:] = [mine]
            persist.ARITH_RECIPE = rec
        self.assertEqual(persist.from_bytes(old_data, w.planet).load_warning, "")   # ... same settings: accepted

    def test_047_2_1_and_046_4_archives_from_before_today_are_not_continued(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))               # no label: written as before 3 December 2026
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
        (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": g2.new_probe()}))
        real = engine.step

        def stop(*_):
            raise AssertionError("continued an archive from before 3 December 2026")
        engine.step = stop
        try:
            with self.assertRaises(RuntimeError):
                g4.worker([(1, 1)], 60, d, "")
        finally:
            engine.step = real

    def test_047_2_2_a_failed_mapping_gives_its_reservation_back(self):
        import errno
        from origins import spill
        old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096
        try:
            a = spill.alloc((8192,), np.int8)
            before = spill.reserved_bytes(a)
            real = spill._map

            def nomem(*x):
                raise OSError(errno.ENOMEM, "no memory")
            spill._map = nomem
            try:
                with self.assertRaises(OSError):
                    spill.regrow(a, 16384)
            finally:
                spill._map = real
            self.assertEqual(spill.reserved_bytes(a), before)              # (16,384 before)
            b = spill.regrow(a, 16384)
            self.assertTrue(spill.same_file(a, b))                         # grown in place on retry
        finally:
            spill.SPILL_MIN = old


class Review049(unittest.TestCase):
    """Codex review 049: findings 2 and 4 (failed on main ab5e56d)."""

    def test_2_a_failed_final_write_leaves_no_result(self):
        import tempfile
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))
        real = Path.write_text

        def full(self_, text, *a, **k):
            real(self_, text[:100], *a, **k)                # a short write, then the disk is full
            raise OSError(27, "File too large")
        out = g4.OUT
        g4.OUT, Path.write_text = d, full
        try:
            with self.assertRaises(OSError):
                g4.finish(w, 1, 1, 0.0, g2.new_probe(), "")
        finally:
            g4.OUT, Path.write_text = out, real
        self.assertEqual(list(d.iterdir()), [])            # (an 8 KiB run_w1_s1.json that looked finished before)

    def test_4_compressed_results_are_read(self):
        import gzip
        import json
        import tempfile
        from gates import g4_report as R
        d = Path(tempfile.mkdtemp())
        rec = json.loads((Path(__file__).resolve().parent / "fixtures" / "g4_small_record.json").read_text())
        with gzip.open(d / "run_w1_s1.json.gz", "wt") as f:
            json.dump(rec, f)
        self.assertEqual([R._ident(r) for r in R._load(d)], ["w1_s1"])      # (none before)


class Review049Finding3(unittest.TestCase):
    """Codex review 049, finding 3: building a mature record read every event a dozen times and turned millions of
    rows into lists (4 December 2026: pilot 9's year-11,113 record ran a runner out of memory). The parts below
    must give what the old passes gave."""

    def test_events_of_a_kind_without_reading_every_event(self):
        from origins.state import EventStore
        old = EventStore.HOT, EventStore.BATCH
        EventStore.HOT, EventStore.BATCH = 3, 5
        try:
            kinds = ["a", "b", "outbreak", "c"]
            ev = EventStore({"id": i, "t": i, "kind": kinds[(i * 7) % 4], "data": {}} for i in range(41))
            self.assertGreater(len(ev._offs), 0)
            self.assertGreater(len(ev._hot), 0)
            want = [e["id"] for e in ev if e["kind"] in ("b", "outbreak")]
            self.assertEqual(ev.ids_of(["b", "outbreak"]).tolist(), want)
            self.assertEqual([e["id"] for e in ev.of(["b", "outbreak"])], want)
            self.assertEqual(ev.ids_of(["never"]).tolist(), [])
            cnt = {}
            for e in ev:
                cnt[e["kind"]] = cnt.get(e["kind"], 0) + 1
            self.assertEqual(ev.counts(), cnt)
        finally:
            EventStore.HOT, EventStore.BATCH = old

    def test_check_10_sums_equal_the_rows(self):
        from gates.g3 import contact_tally
        rng = np.random.default_rng(5)
        rows = rng.integers(-1, 40, size=(400, 17)).astype(float)
        rows[:, 3] = rng.integers(0, 4, 400)
        rows[:, 7] = rng.random(400)
        fc = {"never": [0, 0], "recent": [0, 0], "long ago": [0, 0]}
        mixed = {"never": [0, 0], "met": [0, 0]}
        here = False
        for row in rows.tolist():                       # the report's loop before review 049
            if row[3] != 2 or row[5] < 25:
                continue
            here = here or (row[8] > 0 and (row[10] + row[12]) > 0)
            for key, (pi, di) in {"never": (8, 9), "recent": (10, 11), "long ago": (12, 13)}.items():
                fc[key][0] += max(row[pi], 0)
                fc[key][1] += max(row[di], 0)
            if row[8] > 0 and (row[10] + row[12]) > 0:
                mixed["never"][0] += row[8]
                mixed["never"][1] += max(row[9], 0)
                mixed["met"][0] += row[10] + row[12]
                mixed["met"][1] += max(row[11], 0) + max(row[13], 0)
        ct = contact_tally(rows)
        for k in fc:
            self.assertEqual(ct[k], fc[k])
        self.assertEqual(ct["mixed never"], mixed["never"])
        self.assertEqual(ct["mixed met"], mixed["met"])
        self.assertEqual(ct["reached both"], here)
        self.assertEqual(contact_tally(rows.tolist()), ct)          # older records: the rows as lists
        self.assertEqual(contact_tally([])["rows"], 0)

    def test_kept_polities_from_the_table_equal_those_from_the_rows(self):
        from gates import g3
        from origins.sim.polity import PolityLog
        rng = np.random.default_rng(2)
        rows = [[int(y), int(p), int(rng.integers(0, 8)), 1, 2, round(float(rng.random()), 2),
                 round(float(rng.random()), 2), 3, int(rng.integers(0, 4)), 0, 1, 0]
                for y in range(0, 400, 10) for p in rng.choice(3000, 60, replace=False)]
        pl = PolityLog(rows)

        class W:
            tech_writing_log = [[0, 1, 17, 0, 0, 0, 0, 0]]
        a = g3.kept_polities(W, pl, np.random.default_rng([1, 1, 11]))
        b = g3.kept_polities(W, list(pl), np.random.default_rng([1, 1, 11]))
        self.assertEqual(a, b)
        idx = np.flatnonzero(np.isin(pl.arrays()[0][:, 1], list(a)))
        self.assertEqual(pl.rows_at(idx), [r for r in pl if r[1] in a])

    def test_the_disease_rows_stay_beside_the_record(self):
        import json
        import tempfile
        from gates import g3
        d = Path(tempfile.mkdtemp())
        rows = np.arange(34, dtype=float).reshape(2, 17)
        rec = {"status": "completed", "_arrays": {"disease_log": rows}}
        g3.write_record(rec, d / "run_w1_s1.json")
        self.assertNotIn("_arrays", json.loads((d / "run_w1_s1.json").read_text()))
        self.assertTrue(np.array_equal(np.load(d / "run_w1_s1.disease_log.npz")["rows"], rows))

    def test_check_10_spell_sums_equal_the_spells(self):
        from gates.g3 import spell_tally, SPELL_AROUND
        rng = np.random.default_rng(8)
        n = 500
        sp = np.column_stack([rng.integers(0, 3, n), rng.integers(0, 50, n), rng.integers(0, 90, n), np.zeros(n),
                              rng.integers(1, 25, n), rng.integers(0, 9, n), rng.integers(0, 5, n),
                              rng.integers(0, 2 * SPELL_AROUND, n)]).astype(np.int64)
        sp[:, 3] = sp[:, 2] + sp[:, 4] - 1
        r = {"diseases": [{"id": 0, "year": 0, "host": "wild"}, {"id": 1, "year": 40, "host": "cattle"}],
             "diseases_retired": [{"id": 1, "year": 0, "retired": 40, "host": "wild"}]}
        end = 100
        periods = {0: [(0, 10 ** 9, "wild")], 1: [(40, 10 ** 9, "cattle"), (0, 40, "wild")]}
        host_of = lambda s, y: next((h for a, b, h in periods.get(s, []) if a <= y < b), None)   # noqa: E731
        want = {"p_years": 0, "p_dense": 0, "n_wild": 0, "short_wild": 0, "persist": False, "fade": False}
        for d, cell, y0, y1, yrs, _dd, dense, around0 in sp.tolist():   # the report's loop before review 049
            if yrs >= 10:
                want["p_years"] += yrs
                want["p_dense"] += dense
                want["persist"] = True
            if (host_of(d, y0) == "wild" or around0 < SPELL_AROUND) and not y1 >= end - 1:
                want["n_wild"] += 1
                want["short_wild"] += yrs < 10
                want["fade"] = True
        got = spell_tally(r, sp, end)
        self.assertEqual({k: got[k] for k in want}, want)
        self.assertEqual(spell_tally(r, sp.tolist(), end), got)
        self.assertEqual(got["spells"], n)

    def test_census_counts_give_what_checks_3_and_5_read(self):
        from gates import g4
        from gates import g4_report as R
        rng = np.random.default_rng(4)
        census = [[int(y), int(b)] + [0] * 7 + [True] for y in range(0, 1000, 100) for b in range(30)]
        inv = [[int(rng.integers(0, 1100)), int(rng.integers(0, 40)), "x"] for _ in range(800)]
        lost = [[int(rng.integers(0, 1100)), int(rng.integers(0, 40)), "x", bool(rng.integers(0, 2)), 3]
                for _ in range(800)]
        old = R._by_century({"inventions_by_band": inv, "losses_by_band": lost})
        new = R._by_century({"census_counts": g4.census_counts(census, inv, lost)})
        keys = {(row[1], row[0]) for row in census}
        for o, nw in zip(old, new):
            self.assertEqual({k: v for k, v in o.items() if k in keys}, nw)

    def test_the_report_holds_polity_rows_as_a_table_that_reads_back_the_same(self):
        from gates import g4_report as R
        rng = np.random.default_rng(3)
        rows = [[int(y), int(p), int(rng.integers(0, 9)), int(rng.integers(0, 900)), 4, round(float(rng.random()), 2),
                 round(float(rng.random() * 9), 2), 7, int(rng.integers(0, 4)), int(rng.integers(0, 500))]
                + ([int(rng.integers(0, 3)), int(rng.integers(0, 2))] if p % 3 else [])
                for y in range(0, 300, 10) for p in range(60)]
        r = R._table({"polity_log": [list(x) for x in rows]})
        self.assertNotIsInstance(r["polity_log"], list)
        got = list(r["polity_log"])
        self.assertEqual(got, rows)
        self.assertEqual([type(v) for x in got for v in x], [type(v) for x in rows for v in x])
        self.assertEqual(len(r["polity_log"]), len(rows))

    def test_the_report_reads_the_same_with_every_long_part_on_disk(self):
        import json
        import shutil
        import tempfile
        from gates import g4_report as R
        rec = json.loads((Path(__file__).resolve().parent / "fixtures" / "g4_small_record.json").read_text())
        d = Path(tempfile.mkdtemp())
        for k in range(3):
            rec["world_seed"], rec["run_seed"] = k + 1, 1
            (d / f"run_w{k + 1}_s1.json").write_text(json.dumps(rec))
        a = R.report(d)
        old = R.ON_DISK_ROWS
        R.ON_DISK_ROWS = 0                              # every list of rows waits on disk
        try:
            recs = R._load(d)
            self.assertTrue(any(isinstance(v, R._OnDisk) for v in recs[0].values()))
            b = R.report(d)
        finally:
            R.ON_DISK_ROWS = old
            shutil.rmtree(d, True)
        self.assertEqual(a, b)


class Rechecks049b(unittest.TestCase):
    """Codex's recheck of review 049 (findings 1 and 3) and second recheck of review 048 (findings 1 and 2), 4 December
    2026 (each failed on main 83c24be)."""

    @staticmethod
    def _stage(limit_kb=None):
        """The real gates/run_job.sh in scratch, with a stand-in worker that links a finished record and a gzip
        companion of 32 KiB into the results, and a checkpoint from a previous stage (Codex's reproduction)."""
        import gzip
        import hashlib
        import json
        import os
        import shutil
        import subprocess
        import tempfile
        root = Path(__file__).resolve().parent.parent
        t = Path(tempfile.mkdtemp())
        (t / "gates").mkdir()
        for f in ("run_job.sh", "companions.py", "__init__.py"):
            if (root / "gates" / f).exists():               # (no companions.py before 4 December 2026)
                shutil.copy(root / "gates" / f, t / "gates" / f)
        src = t / "src"
        src.mkdir()
        with gzip.open(src / "run_w1_s1.detail.json.gz", "wb", compresslevel=0) as g:
            g.write(os.urandom(32 * 1024))
        side = src / "run_w1_s1.detail.json.gz"
        rec = {"status": "completed", "world_seed": 1, "run_seed": 1, "companions": {side.name: {
            "bytes": side.stat().st_size, "sha256": hashlib.sha256(side.read_bytes()).hexdigest()}}}
        (src / "run_w1_s1.json").write_text(json.dumps(rec))
        (t / "gates" / "fakegate.py").write_text(
            "import os, sys\nfrom pathlib import Path\nd = Path('gates/results_fakegate'); d.mkdir(parents=True, "
            "exist_ok=True)\nfor f in Path(sys.argv[0]).resolve().parent.parent.joinpath('src').iterdir():\n"
            "    os.link(f, d / f.name)\n")
        (t / "req.json").write_text(json.dumps({"gate": "fakegate", "label": "x", "years": 1}))
        ck = t / "ckpt"
        ck.mkdir()
        (ck / "w1_s1.zip").write_bytes(b"checkpoint")
        (ck / "w1_s1.json").write_text("{}")
        lim = f"ulimit -f {limit_kb}; " if limit_kb else ""
        p = subprocess.run(["bash", "-c", f"trap '' XFSZ; {lim}exec gates/run_job.sh req.json run 1:1"], cwd=t,
                           env={**os.environ, "CKPT": str(ck), "PYTHONPATH": str(t)}, capture_output=True,
                           text=True)
        return t, ck, p

    def test_049r_1_a_cut_companion_keeps_the_history_unfinished(self):
        t, ck, p = self._stage(limit_kb=8)                  # an 8 KiB file-size limit while staging
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse((t / "out" / "run_w1_s1.json").exists())           # (copied before)
        self.assertTrue((ck / "w1_s1.zip").exists())                         # (removed before)
        self.assertEqual([f for f in (t / "evidence").iterdir()], [])       # no cut companion left
        self.assertIn("NOT staged", p.stdout)

    def test_049r_1_a_whole_stage_moves_record_and_companion(self):
        t, ck, p = self._stage()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue((t / "out" / "run_w1_s1.json").exists())
        self.assertEqual((t / "evidence" / "run_w1_s1.detail.json.gz").read_bytes(),
                         (t / "src" / "run_w1_s1.detail.json.gz").read_bytes())
        self.assertFalse((ck / "w1_s1.zip").exists())
        self.assertTrue((t / "ckpt_done" / "w1_s1.zip").exists())          # restored if the evidence upload fails

    def test_049r_1_the_record_names_its_companions(self):
        import hashlib
        import json
        import tempfile
        from gates import g3
        d = Path(tempfile.mkdtemp())
        rec = {"status": "completed", "_arrays": {"disease_log": np.arange(12).reshape(3, 4)},
               "_detail": {"tech_inventions": [[1, 2]]}}
        g3.write_record(rec, d / "run_w1_s1.json")
        made = json.loads((d / "run_w1_s1.json").read_text())["companions"]
        self.assertEqual(sorted(made), ["run_w1_s1.detail.json.gz", "run_w1_s1.disease_log.npz"])
        for name, want in made.items():
            b = (d / name).read_bytes()
            self.assertEqual((len(b), hashlib.sha256(b).hexdigest()), (want["bytes"], want["sha256"]))

    def test_049r_3_the_g3_report_reads_records_only(self):
        import gzip
        import json
        import tempfile
        from gates import g3_report
        d = Path(tempfile.mkdtemp())
        rec = json.loads((Path(__file__).resolve().parent / "fixtures" / "g4_small_record.json").read_text())
        with gzip.open(d / "run_w1_s1.json.gz", "wt") as f:
            json.dump(rec, f)
        with gzip.open(d / "run_w1_s1.detail.json.gz", "wt") as f:
            json.dump({"tech_inventions": [[1, 2]] * 2000}, f)
        b = (d / "run_w1_s1.detail.json.gz").read_bytes()
        (d / "run_w1_s1.detail.json.gz").write_bytes(b[:len(b) // 2])      # a cut companion
        self.assertEqual(len(g3_report._load(d)), 1)        # (two, or EOFError with the companion cut, before)

    def test_048r2_1_a_chain_through_an_unrecorded_split_is_counted(self):
        from origins import explain
        from gates import g0
        w = World.new(1, 1, g0._planet(1))
        b = w.living_bands()[1]
        b.parent = w.living_bands()[0].id               # a group's split: no fission event names it
        self.assertIsNone(explain._fission_of(w, b.id))
        good, gaps = set(), set()
        self.assertTrue(explain.resolvable(w, {"band": b.id}, good=good, gaps=gaps))
        self.assertTrue(explain.has_gap({"band": b.id}, gaps))
        self.assertTrue(explain.resolvable(w, {"band": b.id}, good=good, gaps=gaps))     # cached, still counted
        self.assertTrue(explain.has_gap({"band": b.id}, gaps))
        other = w.living_bands()[0]
        self.assertTrue(explain.resolvable(w, {"band": other.id}, good=good, gaps=gaps))
        self.assertFalse(explain.has_gap({"band": other.id}, gaps))

    def test_048r2_2_a_checkpoint_without_the_recipe_is_not_continued(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))
        w.label = ""                                     # labeled, as from 3 December 2026
        env = {k: v for k, v in g0._env().items() if k != "arith_recipe"}       # as written by 439ddb3
        pr = g2.new_probe()
        pr["arm"] = ""
        pr["stage_envs"] = [{**env, "from_year": int(w.year)}]
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
        (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": pr, "arm": ""}))
        real = engine.step

        def stop(*_):
            raise AssertionError("continued a checkpoint without the fingerprint's recipe")
        engine.step = stop
        try:
            with self.assertRaises(RuntimeError) as e:
                g4.worker([(1, 1)], 60, d, "")
        finally:
            engine.step = real
        self.assertIn("recipe", str(e.exception))


class Rechecks049c(unittest.TestCase):
    """Codex's second recheck of review 049 (findings 1 and 2) and third recheck of review 048, 4 December 2026 (each
    failed on main 9746a37)."""

    # a stand-in for gh: a release is a folder under $GHDIR, an asset's id is its name. GHMODE: "drop" loses every
    # upload; "flip" changes one byte of every upload (same name and size); "flip1" only of the first upload.
    GH = r"""#!/usr/bin/env python3
import os, re, shutil, sys
from pathlib import Path
a = sys.argv[1:]
root = Path(os.environ["GHDIR"]); mode = os.environ.get("GHMODE", "")
def opt(name):
    return a[a.index(name) + 1] if name in a else None
def files(rest):
    out = []
    for x in rest:
        if x.startswith("--"):
            break
        out.append(x)
    return out
def put(d, fs):
    d.mkdir(parents=True, exist_ok=True)
    for f in fs:
        if mode == "drop":
            continue
        b = bytearray(Path(f).read_bytes())
        flag = root / ".flipped"
        if mode == "flip" or (mode == "flip1" and not flag.exists()):
            b[-5] ^= 1
            flag.write_text("x")
        (d / Path(f).name).write_bytes(bytes(b))
if a[:2] == ["release", "view"]:
    d = root / a[2]
    if not d.is_dir():
        sys.exit(1)
    if "--json" in a:
        for f in sorted(d.iterdir()):
            print(f"{f.name}\t{f.stat().st_size}")
elif a[:2] == ["release", "create"]:
    put(root / a[2], files(a[3:]))
elif a[:2] == ["release", "upload"]:
    d = root / a[2]
    if not d.is_dir():
        sys.exit(1)
    put(d, files(a[3:]))
elif a[:2] == ["release", "download"]:
    d = root / a[2]
    fs = [f for f in d.iterdir()] if d.is_dir() else []
    if not fs:
        sys.exit(1)
    for f in fs:
        shutil.copy(f, Path(opt("--dir")) / f.name)
elif a[0] == "api" and "DELETE" in a:
    m = re.match(r"repos/[^/]+/[^/]+/releases/assets/(.+)", a[-1])
    for d in root.iterdir():
        if d.is_dir() and (d / m.group(1)).exists():
            (d / m.group(1)).unlink()
elif a[0] == "api":
    tag = re.match(r"repos/[^/]+/[^/]+/releases/tags/(.+)", a[1]).group(1)
    name = re.search(r'select\(\.name == "([^"]+)"\)', opt("--jq")).group(1)
    if (root / tag / name).exists():
        print(name)
else:
    sys.exit(2)
"""

    @classmethod
    def _report(cls, wrap=None, publish=False, mode="", t=None, attempt="1"):
        """The real gates/report_job.sh with a stand-in gate whose report prints a line and one record of 64 KiB.
        `wrap` ("gzip") puts a failing wrapper first on PATH (Codex's reproduction). With `publish`, the job runs
        for real against a local bare repository and the stand-in gh above. A `t` from an earlier call reruns the
        job there (the same run, another attempt)."""
        import json
        import os
        import shutil
        import subprocess
        import tempfile
        root = Path(__file__).resolve().parent.parent
        first = t is None
        t = Path(tempfile.mkdtemp()) if first else t
        (t / "gates").mkdir(exist_ok=True)
        for f in ("report_job.sh", "push_results.sh", "__init__.py", "companions.py"):
            shutil.copy(root / "gates" / f, t / "gates" / f)
        (t / "gates" / "fakegate.py").write_text("print('# report')\n")
        (t / "artifacts" / "run-w1s1").mkdir(parents=True, exist_ok=True)
        (t / "artifacts" / "run-w1s1" / "run_w1_s1.json").write_text(json.dumps({"x": "y" * 65536}))
        (t / "req.json").write_text(json.dumps({"gate": "fakegate", "label": "x", "years": 1}))
        bin_ = t / "bin"
        bin_.mkdir(exist_ok=True)
        for f in bin_.iterdir():
            f.unlink()
        if wrap == "gzip":      # writes the first ten bytes and fails, as Codex's wrapper
            real = shutil.which("gzip")
            (bin_ / "gzip").write_text(f'#!/bin/bash\nif [ "$1" = -t ]; then exec {real} "$@"; fi\n'
                                       f'{real} "$@" | head -c 10; exit 1\n')
            (bin_ / "gzip").chmod(0o755)
        if wrap == "sha256sum":  # fails without a digest, as Codex's wrapper in the fourth recheck of 049
            (bin_ / "sha256sum").write_text("#!/bin/bash\necho 'sha256sum: read error' >&2; exit 1\n")
            (bin_ / "sha256sum").chmod(0o755)
        (bin_ / "gh").write_text(cls.GH)
        (bin_ / "gh").chmod(0o755)
        bare = t / "remote.git"
        if first:
            subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "PYTHONPATH": str(t), "TMPDIR": str(t),
               "REHEARSAL": "0" if publish else "1", "REPO": str(bare) if publish else "",
               "GHDIR": str(t / "releases"), "GHMODE": mode, "GITHUB_REPOSITORY": "o/r", "SHA": "abc", "RUN_ID": "7",
               "RUN_ATTEMPT": attempt}
        env.pop("ORIGINS_MEMGUARD", None)
        (t / "releases").mkdir(exist_ok=True)
        p = subprocess.run(["bash", "gates/report_job.sh", "req.json"], cwd=t, env=env, capture_output=True,
                           text=True)
        return p, t

    def test_049r2_1_a_failed_gzip_fails_the_job_and_publishes_nothing(self):
        p, t = self._report("gzip", publish=True)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("could not be compressed whole", p.stdout)
        self.assertEqual(list((t / "releases").iterdir()), [])  # no release
        self.assertFalse((t / "pub").exists())                  # and nothing for git

    def test_ben_records_go_to_a_release_and_the_report_to_git(self):
        import gzip
        import subprocess
        p, t = self._report(publish=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rel = t / "releases" / "gate-x-7-1"
        self.assertEqual(sorted(f.name for f in rel.iterdir()), ["run_w1_s1.json.gz"])
        self.assertEqual(gzip.decompress((rel / "run_w1_s1.json.gz").read_bytes()),
                         (t / "gates" / "results_fakegate" / "run_w1_s1.json").read_bytes())
        ls = subprocess.run(["git", "-C", str(t / "remote.git"), "ls-tree", "-r", "--name-only", "gate-results"],
                            capture_output=True, text=True).stdout.split()
        self.assertEqual(sorted(ls), ["results/x/RUN.txt", "results/x/records.tsv", "results/x/report.md",
                                      "results/x/request.json"])
        tsv = subprocess.run(["git", "-C", str(t / "remote.git"), "show", "gate-results:results/x/records.tsv"],
                             capture_output=True, text=True).stdout
        import hashlib
        b = (rel / "run_w1_s1.json.gz").read_bytes()
        self.assertEqual(tsv, f"run_w1_s1.json.gz\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\n")

    def test_ben_a_release_without_its_records_publishes_no_report(self):
        import subprocess
        p, t = self._report(publish=True, mode="drop")
        self.assertEqual(p.returncode, 9, p.stdout + p.stderr)
        self.assertIn("does not hold the records", p.stdout)
        r = subprocess.run(["git", "-C", str(t / "remote.git"), "rev-parse", "--verify", "-q", "gate-results"],
                           capture_output=True)
        self.assertNotEqual(r.returncode, 0)                    # git names no records that are not there

    def test_049r3_1_a_failed_rerun_leaves_the_published_release_whole(self):
        import subprocess
        p, t = self._report(publish=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        p2, _ = self._report(publish=True, mode="drop", t=t, attempt="2")     # Actions' rerun of the same run
        self.assertEqual(p2.returncode, 9, p2.stdout + p2.stderr)
        self.assertEqual([f.name for f in (t / "releases" / "gate-x-7-1").iterdir()], ["run_w1_s1.json.gz"])
        run = subprocess.run(["git", "-C", str(t / "remote.git"), "show", "gate-results:results/x/RUN.txt"],
                             capture_output=True, text=True).stdout
        self.assertIn("release gate-x-7-1 ", run)                 # the published report names the whole release

    def test_049r3_2_a_changed_byte_in_the_release_is_not_published(self):
        import subprocess
        p, t = self._report(publish=True, mode="flip")
        self.assertEqual(p.returncode, 9, p.stdout + p.stderr)
        r = subprocess.run(["git", "-C", str(t / "remote.git"), "rev-parse", "--verify", "-q", "gate-results"],
                           capture_output=True)
        self.assertNotEqual(r.returncode, 0)

    def test_049r3_2_a_changed_byte_is_replaced_and_then_published(self):
        import gzip
        p, t = self._report(publish=True, mode="flip1")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        g = (t / "releases" / "gate-x-7-1" / "run_w1_s1.json.gz").read_bytes()
        self.assertEqual(gzip.decompress(g), (t / "gates" / "results_fakegate" / "run_w1_s1.json").read_bytes())

    def test_048r4_a_sidecar_from_another_run_is_refused(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        for case in ("another run", "its own"):
            d = Path(tempfile.mkdtemp())
            w = World.new(1, 1, g0._planet(1))
            w.label = ""
            (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
            other = World.new(1, 1, g0._planet(1))
            other.label = ""
            other.next_band += 1                           # same tick, identity, arm and arithmetic; another world
            (d / "other.zip").write_bytes(persist.to_bytes(other))
            pr = g2.new_probe()
            pr["arm"] = ""
            pr["stage_envs"] = [{**g0._env(), "from_year": int(w.year), "params": g4._params_digest()}]
            sha = g4._sha256(d / ("other.zip" if case == "another run" else "w1_s1.zip"))
            (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": pr, "arm": "",
                                                      "archive_sha256": sha}))
            real = engine.step

            class Stepped(Exception):
                pass

            def stop(*_):
                raise Stepped
            engine.step = stop
            try:
                if case == "another run":
                    with self.assertRaises(RuntimeError) as e:
                        g4.worker([(1, 1)], 60, d, "")
                    self.assertIn("not written with this archive", str(e.exception))
                else:
                    with self.assertRaises(Stepped):          # its own pair continues
                        g4.worker([(1, 1)], 60, d, "")
            finally:
                engine.step = real

    def test_049r4_failed_hashes_are_not_a_match(self):
        import subprocess
        # Codex's case: sha256sum fails on both sides and the release changes a byte: not published
        p, t = self._report("sha256sum", publish=True, mode="flip")
        self.assertEqual(p.returncode, 9, p.stdout + p.stderr)
        r = subprocess.run(["git", "-C", str(t / "remote.git"), "rev-parse", "--verify", "-q", "gate-results"],
                           capture_output=True)
        self.assertNotEqual(r.returncode, 0)
        # and the manifest itself: a file that cannot be hashed stops it with no rows, never a blank digest
        import io
        import tempfile
        from contextlib import redirect_stdout, redirect_stderr
        from gates import companions as C
        d = Path(tempfile.mkdtemp())
        (d / "a.gz").write_bytes(b"x")
        real = C.digest

        def broken(_):
            raise OSError(5, "Input/output error")
        C.digest = broken
        out = io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                self.assertEqual(C.manifest(d), 1)
        finally:
            C.digest = real
        self.assertEqual(out.getvalue(), "")

    def test_048r5_a_checkpoint_continues_only_under_its_parameters(self):
        import json
        import tempfile
        from origins import engine, persist
        from origins import params as P
        from gates import g0, g2, g4
        d = Path(tempfile.mkdtemp())
        w = World.new(1, 1, g0._planet(1))
        w.label = ""
        (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
        pr = g2.new_probe()
        pr["arm"] = ""
        pr["stage_envs"] = [{**g0._env(), "from_year": int(w.year), "params": g4._params_digest()}]
        (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": pr, "arm": "",
                                                  "archive_sha256": g4._sha256(d / "w1_s1.zip")}))
        real, old = engine.step, P.SILER_A2

        def stop(*_):
            raise AssertionError("continued under other parameters")
        engine.step = stop
        P.SILER_A2 = 0.5                                  # Codex's override, as ORIGINS_PARAMS would set it
        try:
            with self.assertRaises(RuntimeError) as e:
                g4.worker([(1, 1)], 60, d, "")
        finally:
            engine.step, P.SILER_A2 = real, old
        self.assertIn("model parameters", str(e.exception))

    def test_048r6_the_parameters_digest_ignores_order_only_where_the_model_does(self):
        import re
        from origins import params as P
        from gates import g4
        base = g4._params_digest()
        old_bare, old_mat = P.PLACE_BARE, P.GOOD_MATERIAL
        try:
            P.PLACE_BARE = dict(reversed(list(old_bare.items())))     # Codex's reordered override: the same model
            self.assertEqual(g4._params_digest(), base)
            P.PLACE_BARE = {**old_bare, "river": old_bare["river"] + 0.01}   # a changed value: another model
            self.assertNotEqual(g4._params_digest(), base)
            P.PLACE_BARE = old_bare
            P.GOOD_MATERIAL = dict(reversed(list(old_mat.items())))   # walked in order, a later good wins
            self.assertNotEqual(g4._params_digest(), base)
        finally:
            P.PLACE_BARE, P.GOOD_MATERIAL = old_bare, old_mat
        # every parameter mapping the code walks is classed by hand as order-sensitive or reviewed order-free
        root = Path(__file__).resolve().parent.parent
        mappings = {k for k in dir(P) if k.isupper() and isinstance(getattr(P, k), dict)}
        walked = set()
        for f in list((root / "origins").rglob("*.py")) + list((root / "gates").rglob("*.py")):
            txt = f.read_text()
            for m in re.finditer(r'P\.([A-Z_0-9]+)\.(?:items|keys|values)\(\)|for [^\n]* in P\.([A-Z_0-9]+)\b'
                                 r'|getattr\(P, "([A-Z_0-9]+)"[^)]*\)\.(?:items|keys|values)\(\)'
                                 r'|(?:list|sorted|tuple)\(P\.([A-Z_0-9]+)\)', txt):
                walked |= {g for g in m.groups() if g}
        walked &= mappings
        self.assertEqual(walked - g4._ORDER_MATTERS - g4._ORDER_FREE_WALKS, set())

    def test_049r2_2_a_failed_results_upload_keeps_the_checkpoints(self):
        import re
        root = Path(__file__).resolve().parent.parent
        wf = (root / ".github" / "workflows" / "gate.yml").read_text()
        jobs = re.split(r"\n  (?=[a-z0-9_-]+:\n)", wf)
        stages = [j for j in jobs if "id: evidence" in j]
        self.assertEqual(len(stages), 24)
        for j in stages:
            # the results upload has an id, and the restore runs when either upload failed, before the checkpoints'
            up = j.index("id: results")
            keep = j.index("steps.results.outcome == 'failure'")
            ck = j.index("path: /tmp/ckpt", keep)
            self.assertLess(up, keep)
            self.assertLess(keep, ck)

    def test_048r3_an_archive_must_match_its_sidecar(self):
        import json
        import tempfile
        from origins import engine, persist
        from gates import g0, g2, g4
        for case in ("no recipe in the archive", "another fingerprint"):
            d = Path(tempfile.mkdtemp())
            w = World.new(1, 1, g0._planet(1))
            w.label = ""
            env = g0._env()
            pr = g2.new_probe()
            pr["arm"] = ""
            pr["stage_envs"] = [{**env, "from_year": int(w.year)}]   # a current sidecar
            real_env = persist.environment
            if case == "no recipe in the archive":
                persist.environment = lambda: {k: v for k, v in real_env().items() if k != "arith_recipe"}
            else:
                persist.environment = lambda: {**real_env(), "arith": "0000000000000000"}
            try:
                (d / "w1_s1.zip").write_bytes(persist.to_bytes(w))
            finally:
                persist.environment = real_env
            (d / "w1_s1.json").write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "probe": pr, "arm": ""}))
            real = engine.step

            def stop(*_):
                raise AssertionError(f"continued an archive that does not match its sidecar ({case})")
            engine.step = stop
            try:
                with self.assertRaises(RuntimeError, msg=case) as e:
                    g4.worker([(1, 1)], 60, d, "")
            finally:
                engine.step = real
            # the first is the new check; the second was already stopped by the load warning, and stays stopped
            self.assertIn("does not match its sidecar" if case.startswith("no") else "not continued", str(e.exception))
