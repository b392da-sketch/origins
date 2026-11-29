"""Large arrays in mapped files, and the polity log as a table (Ben, 29 November 2026, after G4a pilot 5)."""
import io
import json
import unittest
import zipfile

import numpy as np

from origins import engine, persist, spill
from origins.sim import polity
from origins.state import World
from origins.worldgen import generate


class Spill(unittest.TestCase):
    def setUp(self):
        self.old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096

    def tearDown(self):
        spill.SPILL_MIN = self.old

    def test_a_large_array_is_mapped_and_grows_in_place_keeping_every_value(self):
        a = spill.alloc((1000, 3), np.int32, -1)
        self.assertTrue(spill.is_spilled(a))
        self.assertTrue((a == -1).all())
        a[:] = np.arange(3000, dtype=np.int32).reshape(1000, 3)
        b = spill.regrow(a, 4000, -1)
        self.assertTrue(spill.same_file(b, a))                  # the same file, grown
        self.assertIs(type(b), np.ndarray)                      # a plain array (np.memmap's methods are slow)
        self.assertTrue((b[:1000] == np.arange(3000).reshape(1000, 3)).all())
        self.assertTrue((b[1000:] == -1).all())
        small = spill.alloc(10, np.float64, 0.5)
        self.assertFalse(spill.is_spilled(small))
        c = spill.regrow(small, 2000, 0.25)                      # an ordinary array that becomes large moves out
        self.assertTrue(spill.is_spilled(c))
        self.assertTrue((c[:10] == 0.5).all() and (c[10:] == 0.25).all())

    def test_a_world_with_mapped_arrays_saves_replays_and_digests_as_one_without(self):
        w = World.new(1, 1, generate(1))
        engine.step(w, 4 * 40)
        data = persist.to_bytes(w)
        spill.SPILL_MIN = 2 ** 62                                # nothing mapped
        w0 = persist.from_bytes(data, w.planet)
        spill.SPILL_MIN = 256
        w1 = persist.from_bytes(data, w.planet)
        self.assertTrue(spill.is_spilled(w1.people.birth) or spill.is_spilled(w1.minor["land_move"]._i))
        self.assertFalse(spill.is_spilled(w0.people.alive))
        self.assertEqual(persist.digest(w0), persist.digest(w1))
        engine.step(w0, 4 * 10)
        engine.step(w1, 4 * 10)
        self.assertEqual(persist.digest(w0), persist.digest(w1))
        self.assertEqual(len(w0.events), len(w1.events))


class PolityLogTable(unittest.TestCase):
    ROWS = [[100, 3, 4, 250, 2, 1.25, 3.5, 5, 2, 812, 2, 1], [110, 3, 5, 260, 2, 0.75, 3.25, 5, 2, 812, 1, 0],
            [110, 7, 3, 90, 1, 2.0, 1.0, 0, 1, 77, 1, 3]]

    def test_it_behaves_as_the_list_of_rows(self):
        g = polity.PolityLog(self.ROWS)
        self.assertEqual(list(g), self.ROWS)
        self.assertEqual(g[1], self.ROWS[1])
        self.assertEqual(g[-1], self.ROWS[-1])
        self.assertEqual(g[0:2], self.ROWS[0:2])
        self.assertEqual(len(g), 3)
        self.assertEqual(json.dumps(list(g)), json.dumps(self.ROWS))      # the same values, types and all
        del g[:-2]
        self.assertEqual(list(g), self.ROWS[-2:])
        with self.assertRaises(ValueError):
            g.append([1, 2, 3])
        with self.assertRaises(ValueError):
            g.append([1.5, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
        for _ in range(3000):                                    # grows
            g.append(self.ROWS[0])
        self.assertEqual(g[-1], self.ROWS[0])

    def test_saves_keep_it_as_arrays_and_older_saves_load_their_rows(self):
        w = World.new(1, 1, generate(1))
        w.polity_log = polity.PolityLog(self.ROWS)
        data = persist.to_bytes(w)
        z = zipfile.ZipFile(io.BytesIO(data))
        meta = json.loads(z.read("meta.json"))
        self.assertNotIn("polity_log", meta["polity"])
        self.assertIn("polity_log_i.npy", zipfile.ZipFile(io.BytesIO(z.read("arrays.npz"))).namelist())
        w2 = persist.from_bytes(data, w.planet)
        self.assertEqual(list(w2.polity_log), self.ROWS)
        self.assertEqual(persist.digest(w2), persist.digest(w))
        old = polity.to_json(w)                                  # an older save: the rows in meta.json
        self.assertEqual(old["polity_log"], self.ROWS)
        w3 = World.new(1, 1, generate(1))
        polity.from_json(w3, old)
        self.assertEqual(list(w3.polity_log), self.ROWS)


if __name__ == "__main__":
    unittest.main()


class Review045(unittest.TestCase):
    """Codex review 045: each test failed on wip-cold 2839370."""

    def setUp(self):
        self.old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096

    def tearDown(self):
        spill.SPILL_MIN = self.old

    def test_1_ten_value_rows_from_before_conquest_load_and_keep_their_width(self):
        rows = [[100, 3, 4, 250, 2, 1.25, 3.5, 5, 2, 812], [110, 3, 5, 260, 2, 0.75, 3.25, 5, 2, 812, 1, 0]]
        w = World.new(1, 1, generate(1))
        polity.from_json(w, {"polity_log": rows})
        self.assertEqual(list(w.polity_log), rows)
        self.assertEqual(w.polity_log[0], rows[0])
        w2 = persist.from_bytes(persist.to_bytes(w), w.planet)       # and through a save, as arrays
        self.assertEqual(list(w2.polity_log), rows)
        self.assertEqual(persist.digest(w), persist.digest(w2))
        del w2.polity_log[:1]
        self.assertEqual(list(w2.polity_log), rows[1:])

    def test_2_people_are_restored_one_column_at_a_time(self):
        import weakref
        from origins.state import People
        w = World.new(1, 1, generate(1))
        engine.step(w, 4 * 20)
        data = persist.to_bytes(w)
        live, seen = [], []
        get, make = persist._LazyArrays.__getitem__, People.from_arrays.__func__

        def counting_get(self_, k):
            a = get(self_, k)
            if k.startswith("p_"):
                live.append(weakref.ref(a))
            return a

        def counting_make(cls, d):
            p = make(cls, d)
            seen.append(sum(r() is not None for r in live))
            return p
        persist._LazyArrays.__getitem__ = counting_get
        People.from_arrays = classmethod(counting_make)
        try:
            persist.from_bytes(data, w.planet)
        finally:
            persist._LazyArrays.__getitem__ = get
            People.from_arrays = classmethod(make)
        self.assertGreater(len(live), 10)
        self.assertLessEqual(seen[0], 1)                 # (29 of 29 before)

    def test_3_dropping_the_oldest_rows_copies_nothing(self):
        import tracemalloc
        n = 300_005
        g = polity.PolityLog.from_arrays(np.tile(np.arange(10), (n, 1)), np.tile([1.25, 3.5], (n, 1)))
        tracemalloc.start()
        del g[:-300_000]
        del g[:-400_000]                                  # below the cap: nothing to do
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        self.assertLess(peak, 100_000)                    # (29 MB before)
        self.assertEqual(len(g), 300_000)
        for k in range(1_000_000):                        # the unused start is reused, rows kept in order
            g.append([k, 1, 2, 3, 4, 0.5, 0.25, 7, 8, 9, 10, 11])
            if k % 100_000 == 0:
                del g[:-300_000]
        del g[:-300_000]
        self.assertEqual(len(g), 300_000)
        self.assertEqual(g[0][0], 700_000)
        self.assertEqual(g[-1][0], 999_999)
        self.assertLessEqual(len(g._i), 2 * 400_000)

    def test_4_mapped_files_are_gone_with_their_arrays_and_with_the_process(self):
        import gc
        import os
        import signal
        import subprocess
        import sys
        a = spill.alloc((10_000,), np.int64)
        self.assertTrue(spill.is_spilled(a))
        self.assertEqual(os.listdir(spill.folder()), [])  # removed from the folder as soon as it is mapped
        n0 = spill.live()[0]
        b = spill.regrow(a, 40_000)
        del a, b
        gc.collect()
        self.assertEqual(spill.live()[0], n0 - 1)          # its handle closed: the system frees the disk
        code = ("import os,signal,numpy as np\nfrom origins import spill\nspill.SPILL_MIN=4096\n"
                "a=spill.alloc((10000,),np.int64); a[:]=1\nprint(spill.folder(),flush=True)\n"
                "os.kill(os.getpid(),signal.SIGTERM)")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertEqual(r.returncode, -signal.SIGTERM)
        d = r.stdout.strip()
        self.assertEqual(os.listdir(d) if os.path.isdir(d) else [], [])

    def test_5_a_mapped_array_holds_its_disk_from_the_start(self):
        a = spill.alloc((1 << 18,), np.int64)
        self.assertGreaterEqual(spill.reserved_bytes(a), a.nbytes)      # (0 before: a sparse file)
        b = spill.regrow(a, 1 << 19)
        self.assertGreaterEqual(spill.reserved_bytes(b), b.nbytes)
        from gates import g4
        line = g4._mem_line()
        for part in ("anon", "available", "dirty", "mapped"):
            self.assertIn(part, line)
        self.assertIn("mapped", g4._disk_free("/tmp"))

    def test_6_polity_arrays_that_do_not_match_are_refused(self):
        with self.assertRaises(ValueError):
            polity.PolityLog.from_arrays(np.zeros((2, 10), np.int64), np.array([[1.25, 2.5]]))
        with self.assertRaises(ValueError):
            polity.PolityLog.from_arrays(np.zeros((2, 9), np.int64), np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            polity.PolityLog.from_arrays(np.zeros((2, 10), np.int64), np.zeros((2, 2)), widths=[12])


class Review045Recheck(unittest.TestCase):
    """Codex's recheck of review 045: each test failed on wip-cold a6ed7f9."""

    def setUp(self):
        self.old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096

    def tearDown(self):
        spill.SPILL_MIN = self.old

    def test_1_growing_again_after_a_failed_reservation_reserves_the_whole_array(self):
        import errno
        a = spill.alloc((1 << 18,), np.int64)
        real = spill._reserve

        def full(*_):
            raise OSError(errno.ENOSPC, "no space")
        spill._reserve = full
        try:
            with self.assertRaises(OSError):
                spill.regrow(a, 1 << 19)
        finally:
            spill._reserve = real
        b = spill.regrow(a, 1 << 19)
        self.assertGreaterEqual(spill.reserved_bytes(b), b.nbytes)

    def test_2_a_part_or_strided_view_of_a_mapping_is_copied_and_filled(self):
        a = spill.alloc((4096, 2), np.int64)
        a[:] = np.arange(8192).reshape(4096, 2)
        c = spill.regrow(a[:3], 6, 0)
        self.assertEqual(c[:3].tolist(), a[:3].tolist())
        self.assertEqual(c[3:].tolist(), [[0, 0]] * 3)
        v = a[::2]
        d = spill.regrow(v, len(v) + 3, -1)
        self.assertTrue((d[:len(v)] == v).all() and (d[len(v):] == -1).all())

    def test_3_a_log_restored_at_its_cap_does_not_double(self):
        g = polity.PolityLog.from_arrays(np.zeros((3200, 10), np.int64), np.zeros((3200, 2)))
        cap = len(g._i)
        for k in range(5000):
            g.append([k] * 5 + [0.5, 0.5] + [1] * 5)
            del g[:-3200]
        self.assertEqual(len(g._i), cap)
        self.assertEqual(g[-1][0], 4999)
        self.assertEqual(g[0][0], 4999 - 3199)

    def test_4_widths_are_checked_before_they_are_narrowed(self):
        for wd in ([10, 266], [12, 10.5]):
            with self.assertRaises(ValueError):
                polity.PolityLog.from_arrays(np.zeros((2, 10), np.int64), np.zeros((2, 2)), widths=np.array(wd))
        g = polity.PolityLog.from_arrays(np.zeros((2, 10), np.int64), np.zeros((2, 2)), widths=np.array([10, 12]))
        self.assertEqual([len(r) for r in g], [10, 12])


class Review045Recheck2(unittest.TestCase):
    """Codex's second recheck of review 045: tests 1 and 3 failed on wip-cold c40d605."""

    def setUp(self):
        self.old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096

    def tearDown(self):
        spill.SPILL_MIN = self.old

    @staticmethod
    def _row(k):
        return [k] * 5 + [0.5, 0.5] + [1] * 5

    @staticmethod
    def _restored(n, limit):
        g = polity.PolityLog.from_arrays(np.zeros((n, 10), np.int64), np.zeros((n, 2)))
        g.limit = limit
        return g

    def test_1_codex_fixtures_do_not_double(self):
        g = self._restored(3200, 3200)
        for k in range(799):
            g.append(self._row(k))
        del g[:-3200]
        g.append(self._row(1))
        g.append(self._row(2))
        self.assertLessEqual(len(g._i), 3201 * 3 // 2)
        g = self._restored(3199, 3200)
        for k in range(802):
            g.append(self._row(k))
            del g[:-3200]
        self.assertLessEqual(len(g._i), 3200 * 3 // 2)

    def test_2_a_year_of_rows_then_a_trim_keeps_capacity_bounded_and_rows_in_order(self):
        rng = np.random.default_rng(5)
        cap, k = 30_000, 0
        g = self._restored(29_000, cap)
        for year in range(2_000):                         # as the simulation: a year's rows, then the trim
            for _ in range(int(rng.integers(0, 600))):
                g.append(self._row(k))
                k += 1
            del g[:-cap]
            self.assertLessEqual(len(g._i), (cap + 600) * 3 // 2)
        self.assertEqual(len(g), cap)
        self.assertEqual([r[0] for r in g[-3:]], [k - 3, k - 2, k - 1])
        self.assertEqual(g[0][0], k - cap)
        h = polity.PolityLog()                            # a log still growing doubles as before
        for i in range(5000):
            h.append(self._row(i))
        self.assertEqual(len(h._i), 8192)

    def test_3_an_older_mapping_of_a_grown_file_is_copied_and_filled(self):
        a = spill.alloc((4096,), np.int64)
        b = spill.regrow(a, 8192)
        b[len(a):] = 17
        c = spill.regrow(a, len(a) + 1024, 0)
        self.assertFalse(c[len(a):].any())
        self.assertTrue((b[len(a):] == 17).all())          # the newer mapping is untouched


class Review045Recheck3(unittest.TestCase):
    """Codex's third recheck of review 045: test 1 failed on wip-cold 7878bac."""

    def setUp(self):
        self.old = spill.SPILL_MIN
        spill.SPILL_MIN = 4096

    def tearDown(self):
        spill.SPILL_MIN = self.old

    @staticmethod
    def _restored(n, limit):
        g = polity.PolityLog.from_arrays(np.zeros((n, 10), np.int64), np.zeros((n, 2)))
        g.limit = limit
        return g

    def test_1_codex_fixtures(self):
        g = self._restored(2800, 3200)
        for _ in range(8):
            for k in range(100):
                g.append(Review045Recheck2._row(k))
            del g[:-3200]
        self.assertLessEqual(len(g._i), 4000)            # (7,000 before)
        g = self._restored(3200, 3200)
        for k in range(801):
            g.append(Review045Recheck2._row(k))
        del g[:-3200]
        self.assertLessEqual(len(g._i), 5000)            # (8,000 before)

    def test_2_capacity_never_passes_a_quarter_above_the_limit_and_a_year(self):
        """Any restore size, any batches: capacity <= 1.25 x (limit + largest batch) (and the floor of 1,024)."""
        rng = np.random.default_rng(11)
        for trial in range(40):
            limit = int(rng.integers(2_000, 20_000))
            g = self._restored(int(rng.integers(0, limit + 1)), limit)
            top, k, ref = 0, 0, None
            for year in range(int(rng.integers(50, 400))):
                b = int(rng.integers(0, limit // (2 if trial % 4 == 0 else 20)))
                top = max(top, b)
                for _ in range(b):
                    g.append(Review045Recheck2._row(k))
                    k += 1
                del g[:-limit]
                self.assertLessEqual(len(g._i), max(1024, (limit + top) * 5 // 4 + 1), (trial, year))
            if len(g) and k:
                self.assertEqual(g[-1][0], k - 1)
                self.assertEqual(g[0][0], max(k - len(g), g[0][0]))
