"""History store, build piece 2: events are sealed at the end of a step, never inside one (contract G2)."""
import ast
import copy
import json
import pickle
import unittest
from pathlib import Path
from unittest import mock

from origins import engine, interventions, persist
from origins import params as P
from origins.frozen import FrozenDict, FrozenList, SealedError, freeze, thaw
from origins.frozen import loads as frozen_loads
from origins.state import EventStore, World
from origins.worldgen import generate

ROOT = Path(__file__).resolve().parents[1]


def limits(hot, batch):
    return mock.patch.multiple(EventStore, HOT=hot, BATCH=batch)


def ev(i, kind="flood", **data):
    return {"id": i, "t": i, "kind": kind, "cell": 0, "band": -1, "person": -1, "causes": [{"note": "n"}],
            "data": data or {"n": [1, 2]}}


def text(w):
    return [json.dumps(e) for e in w.events]


class RealSystemsLoseNothing(unittest.TestCase):
    """Test 7 of the contract: the smallest limits with the real systems give the history of unlimited memory."""

    @classmethod
    def setUpClass(cls):
        cls.pl = generate(1)

    def history(self, hot, batch, years, disease, save_at=None, rates=None):
        with limits(hot, batch), mock.patch.multiple(P, DISEASE=disease, **(rates or {})):
            w = World.new(1, 1, self.pl)
            spread = 0
            for y in range(years):
                engine.step(w, 4)
                spread += any(h["kind"] == "outbreak" for h in w.hazards)
                if (bool(w.hazards) if save_at == "spreading" else y in (save_at or ())):
                    w = persist.from_bytes(persist.to_bytes(w), self.pl)
            return w, spread

    # rates that make M1's outbreaks common, mild and lasting in a young world (for the test only)
    M1 = {"OUTBREAK_RATE": P.OUTBREAK_RATE * 4000, "OUTBREAK_SPREAD": 0.9, "OUTBREAK_DEATHS": 0.03,
          "OUTBREAK_IMMUNITY": 0.1, "FLOOD_RATE": P.FLOOD_RATE * 5}

    def test_spreading_outbreaks_floods_and_raids(self):
        """M1's outbreaks are updated for years; here they are common, start, spread, are saved mid-spread and end."""
        a, spread = self.history(10 ** 9, 10 ** 9, 150, False, rates=self.M1)
        self.assertGreater(spread, 5)                                       # some lasted past the step that made them
        want = text(a)
        self.assertTrue(any('"ended"' in x for x in want))
        for hot, batch, save in ((0, 0, None), (0, 0, "spreading"), (2, 5, (40, 90))):
            with self.subTest(hot=hot, batch=batch, save=save):
                b, _ = self.history(hot, batch, 150, False, save, self.M1)
                self.assertEqual(text(b), want)
                self.assertEqual(persist.digest(b), persist.digest(a))
                self.assertGreater(len(b.events._offs), 0)
                self.assertEqual(b.events._open, {h["event"] for h in b.hazards})

    def test_wars_and_named_diseases(self):
        rates = {"FLOOD_RATE": P.FLOOD_RATE * 5}
        a, _ = self.history(10 ** 9, 10 ** 9, 300, True, rates=rates)
        self.assertIn("war", a.events.counts())
        b, _ = self.history(0, 0, 300, True, rates=rates)
        self.assertEqual(text(b), text(a))
        self.assertEqual(persist.digest(b), persist.digest(a))

    def test_an_event_reads_the_same_from_memory_and_disk(self):
        a, _ = self.history(10 ** 9, 10 ** 9, 100, False, rates=self.M1)
        for e in a.events:
            self.assertEqual(json.loads(json.dumps(e)), e)                  # no tuples, number keys or NumPy values


class Sealing(unittest.TestCase):
    def store(self, hot=2, batch=4):
        with limits(hot, batch):
            s = EventStore()
            for i in range(6):
                s.append(ev(i, "outbreak" if i in (1, 4) else "flood"))
            s.seal({1, 4})
        self.assertEqual((len(s._offs), len(s._hot)), (4, 2))               # 0-3 on disk but for 1; 4 and 5 in memory
        return s

    def test_nothing_moves_inside_a_step(self):
        with limits(0, 0):
            s = EventStore()
            for i in range(5):
                s.append(ev(i))
            self.assertEqual(len(s._offs), 0)
            s[0]["data"]["deaths"] = 7                                      # its maker writes the outcome later
            s.seal()
            self.assertEqual(len(s._offs), 5)
            self.assertEqual(s[0]["data"]["deaths"], 7)

    def test_writes_into_sealed_events_are_errors(self):
        s = self.store()
        for name, read in {"disk": lambda: s[0], "memory": lambda: s[5], "negative": lambda: s[-1],
                           "iteration": lambda: next(iter(s)), "iteration, memory": lambda: list(s)[5],
                           "slice": lambda: s[0:1][0], "slice, memory": lambda: s[5:][0],
                           "of a kind": lambda: next(s.of(["flood"]))}.items():
            for what, write in {
                    "event": lambda e: e.__setitem__("cell", 3), "delete": lambda e: e.__delitem__("cell"),
                    "data": lambda e: e["data"].__setitem__("deaths", 1), "update": lambda e: e["data"].update(a=1),
                    "nested list": lambda e: e["data"]["n"].append(3), "causes": lambda e: e["causes"].append({}),
                    "a cause": lambda e: e["causes"][0].__setitem__("note", "x"),
                    "setdefault": lambda e: e["data"].setdefault("z", 1), "sort": lambda e: e["data"]["n"].sort(),
                    "pop": lambda e: e["data"].pop("n")}.items():
                with self.subTest(read=name, write=what), self.assertRaises(SealedError):
                    write(read())
        self.assertEqual([dict(e) for e in s if e["kind"] == "flood"], [ev(i) for i in (0, 2, 3, 5)])

    def test_open_outbreaks_change_until_they_end(self):
        s = self.store()
        for i in (1, 4):                                                    # one past the memory window, one in it
            s[i]["data"]["cells"] = 9
        with limits(2, 4):
            s.seal({4})                                                     # 1 ended
        self.assertEqual(s._keep, {})
        self.assertEqual(s[1]["data"]["cells"], 9)
        with self.assertRaises(SealedError):
            s[1]["data"]["cells"] = 10
        s[4]["data"]["cells"] = 11
        s.seal()
        self.assertEqual(s[4]["data"]["cells"], 11)
        with self.assertRaises(SealedError):
            s[4]["data"]["cells"] = 12
        self.assertEqual([e["id"] for e in s], list(range(6)))              # a late one is read in its own place
        self.assertEqual([e["id"] for e in s.of(["outbreak"])], [1, 4])
        with self.assertRaises(SealedError):
            s.seal({1})                                                     # a sealed event cannot be reopened

    def test_a_saved_record_is_read_sealed(self):
        """Read in several batches, with open events in the earlier and later ones."""
        rows = [ev(i, "outbreak" if i % 9 == 1 else "flood") for i in range(40)]
        with limits(3, 7):
            s = EventStore((copy.deepcopy(e) for e in rows), {1, 10, 37})
            self.assertEqual(s._sealed, 40)
            self.assertGreater(len(s._offs), 30)
            for i in range(40):
                if i in (1, 10, 37):
                    s[i]["data"]["cells"] = i
                else:
                    with self.assertRaises(SealedError):
                        s[i]["data"]["cells"] = i
            s.seal()
        want = [e | {"data": e["data"] | {"cells": i}} if i in (1, 10, 37) else e for i, e in enumerate(rows)]
        self.assertEqual(list(s), want)
        with self.assertRaises(SealedError):
            EventStore(rows, {40})

    def test_an_event_that_does_not_exist_cannot_be_open(self):
        with self.assertRaises(SealedError):
            self.store().seal({1, 4, 6})

    def test_pop_only_within_the_step(self):
        s = self.store()
        s.append(ev(6))
        self.assertEqual(s.pop()["id"], 6)
        with self.assertRaises(SealedError):
            s.pop()
        self.assertEqual(len(s), 6)

    def test_a_list_shared_with_the_maker_is_copied(self):
        causes = [{"note": "a"}]
        s = EventStore()
        s.append({**ev(0), "causes": causes})
        s.seal()
        causes.append({"note": "b"})
        self.assertEqual(s[0]["causes"], [{"note": "a"}])


class Steps(unittest.TestCase):
    def test_a_step_ends_sealed_and_an_intervention_waits_for_the_next(self):
        w = World.new(1, 1, generate(1))
        engine.step(w, 1)
        with self.assertRaises(SealedError):
            w.events[0]["data"]["x"] = 1
        e = interventions.food_shock(w, [int(w.living_bands()[0].cell)], 0.5, 2, "a test")
        self.assertEqual(w.events._sealed, e)
        engine.step(w, 1)
        self.assertEqual(w.events._sealed, len(w.events))

    def test_extinction_is_sealed(self):
        w = World.new(1, 1, generate(1))
        with mock.patch.object(World, "living_bands", lambda self: []):
            with mock.patch.object(engine, "PHASES", []), mock.patch.object(engine.observe, "begin_tick"), \
                    mock.patch.object(engine.observe, "end_tick"), mock.patch.object(engine.bands, "sweep_rows"):
                engine.step(w, 5)
        self.assertEqual(w.events[-1]["kind"], "extinction")
        self.assertEqual(w.events._sealed, len(w.events))


class ReadOnlyValues(unittest.TestCase):
    def test_parsing_gives_what_freezing_gives(self):
        for x in (ev(0), ev(1, n=[[1, [2, {"a": [3]}]], {}], z=None, s="é\u2028", d={"b": {"c": []}})):
            line = json.dumps(x).encode()
            a, b = frozen_loads(line), freeze(x)
            self.assertEqual((a, json.dumps(a)), (x, json.dumps(x)))

            def kinds(v):
                inner = v.values() if isinstance(v, dict) else v if isinstance(v, list) else ()
                return [type(v)] + [kinds(i) for i in inner]
            self.assertEqual(kinds(a), kinds(b))
            self.assertNotIn(dict, [type(a), type(b)])

    def test_they_read_as_ordinary_values(self):
        e = freeze(ev(0, n=(1, [2]), d={"a": 1}))
        self.assertIsInstance(e, dict)
        self.assertEqual(e["data"], {"n": [1, [2]], "d": {"a": 1}})
        self.assertEqual(json.dumps(e), json.dumps(ev(0, n=[1, [2]], d={"a": 1})))
        self.assertIs(copy.deepcopy([e])[0], e)                             # a copied world's sealed events stay sealed
        c = thaw(e)
        c["data"]["n"][1].append(3)                                         # ordinary, all the way down
        self.assertEqual(e["data"]["n"], [1, [2]])
        p = pickle.loads(pickle.dumps(e))
        self.assertEqual(p, e)
        self.assertIsInstance(p["data"], FrozenDict)

    def test_every_changing_method_is_refused(self):
        """Compared with dict's and list's own methods, so one a later Python adds is noticed."""
        reads = {"copy", "get", "items", "keys", "values", "fromkeys", "count", "index"}
        for frozen, plain in ((FrozenDict, dict), (FrozenList, list)):
            for name in (n for n in dir(plain) if not n.startswith("_") and n not in reads):
                self.assertIsNot(getattr(frozen, name), getattr(plain, name), f"{plain.__name__}.{name}")
        d, l_ = freeze({"a": 1}), freeze([1])
        with self.assertRaises(SealedError):
            d |= {"b": 2}
        with self.assertRaises(SealedError):
            l_ += [2]
        with self.assertRaises(SealedError):
            l_ *= 2
        with self.assertRaises(SealedError):
            del l_[0]


CHANGES = {"update", "pop", "popitem", "setdefault", "clear", "append", "extend", "insert", "remove", "sort", "reverse"}


def event_writes(tree):
    """(function, line) of each write into an event read from `….events[…]`, directly or through a local name."""
    def from_events(x, names):
        while isinstance(x, (ast.Subscript, ast.Attribute)):
            if isinstance(x, ast.Subscript) and isinstance(x.value, ast.Attribute) and x.value.attr == "events":
                return True
            x = x.value
        return isinstance(x, ast.Name) and x.id in names

    out = set()
    for fn in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.Lambda))):
        names = set()
        for n in ast.walk(fn):
            if isinstance(n, ast.Assign) and from_events(n.value, set()):
                names |= {t.id for t in n.targets if isinstance(t, ast.Name)}
            if isinstance(n, (ast.For, ast.comprehension)) and any(
                    isinstance(a, ast.Attribute) and a.attr == "events" for a in ast.walk(n.iter)):
                names |= {t.id for t in ast.walk(n.target) if isinstance(t, ast.Name)}
        for n in ast.walk(fn):
            targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else \
                [n.target] if isinstance(n, ast.AugAssign) else []
            hit = any(isinstance(t, ast.Subscript) and from_events(t, names) for t in targets) or (
                isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in CHANGES
                and isinstance(n.func.value, ast.Subscript) and from_events(n.func.value, names))
            if hit:
                out.add((getattr(fn, "name", "<lambda>"), n.lineno))
    return out


class WriteSites(unittest.TestCase):
    """Every place that changes an event after making it. A new one must be checked: it may write only in the step
    that made the event, or to an outbreak the active hazards name."""
    KNOWN = {("origins/sim/conflict.py", "_fight"), ("origins/sim/disease.py", "_epidemics"),
             ("origins/sim/hazards.py", "struck"), ("origins/sim/hazards.py", "yearly"),
             ("origins/sim/hazards.py", "outbreaks"), ("origins/sim/hazards.py", "_strike_outbreak")}

    def test_the_list_is_complete(self):
        found = set()
        for d in ("origins", "gates"):
            for p in sorted((ROOT / d).rglob("*.py")):
                for fn, _ in event_writes(ast.parse(p.read_text(encoding="utf-8"))):
                    found.add((p.relative_to(ROOT).as_posix(), fn))
        self.assertEqual(found, self.KNOWN)

    def test_the_finder_finds(self):
        src = ("def a(w):\n    w.events[3]['data']['x'] = 1\n"
               "def b(w):\n    e = w.events[3]['data']\n    e['x'] += 1\n"
               "def c(w):\n    for e in w.events:\n        e['causes'].append(1)\n"
               "def d(w):\n    return w.events[3]['data'].get('x')\n")
        self.assertEqual({f for f, _ in event_writes(ast.parse(src))}, {"a", "b", "c"})


if __name__ == "__main__":
    unittest.main()
