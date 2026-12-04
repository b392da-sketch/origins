"""Faults found by the G4a run itself (run 47338682252, 5 December 2026)."""
import unittest

from origins.state import World
from origins.worldgen import generate
from origins.sim import bands, groups


def world():
    return World.new(1, 1, generate(1))


class GhostGroup(unittest.TestCase):
    """Planet 2 seed 3 and planet 5 seed 9 stopped in stage 1: 'group rows [...] hold people but their bands have
    ended'. In fission_and_merge a group that was empty when the pass began, and was joined by people moving in from a
    neighbouring group earlier in the same pass (groups.transfer), was ended as 'no surviving members' with them
    inside, from the size taken at the start. Reproduced on planet 5 seed 9 at tick 10551 (year 2638): band 79958
    ended with 29 people in its group row; the next births pass raised. Before the per-band rows were folded
    (November 2026) nothing raised: such people lived on in a row with no band."""

    def test_a_band_with_people_in_its_group_row_does_not_end(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        self.assertGreater(w.groups.total(b.group), 0)
        with self.assertRaises(RuntimeError):
            bands.end_band(w, b, "no surviving members")
        self.assertTrue(b.alive)

    def test_a_group_joined_after_the_pass_began_lives_on(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        n = w.groups.total(b.group)
        ids, pos = w.live_index()
        real = w.live_sizes

        calls = []

        def stale():                       # the fission pass's sizes, taken as it began: b empty, before people
            out = real().copy()            # moved in; the merge pass that follows reads them afresh
            if not calls:
                out[pos[b.id]] = 0.0
            calls.append(1)
            return out
        w.live_sizes = stale
        try:
            bands.fission_and_merge(w)
        finally:
            del w.live_sizes
        self.assertTrue(b.alive)
        self.assertEqual(w.groups.total(b.group), n)
        rows = w.groups.rows()
        live = {x.id for x in w.living_bands()}
        held = rows[(w.groups.F[rows].sum(1) + w.groups.M[rows].sum(1)) > 0]
        self.assertTrue(all(int(w.groups.band[r]) in live for r in held))   # nobody in a row without a band


if __name__ == "__main__":
    unittest.main()
