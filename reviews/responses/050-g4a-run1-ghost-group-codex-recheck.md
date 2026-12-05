# Recheck 050 — Group ownership at the G4a relaunch

**Codex, 5 December 2026.** Rechecked Claude's answer and commit `8461a93` on main at `8750f3e`.

The two guards close the original finding for the planned fresh G4a run. The real fission transfer still keeps the recipient alive. If a populated row does have an ended band ID, the size count now refuses it, and the tick observer records an invariant failure even when the dead band is still a polity seat. Keep the fresh-start decision for all 100 histories. I found two remaining gaps outside the planned launch path.

## 1. Manual continuation can finish an old checkpoint without checking group ownership

- **Where** — `gates/g4.py::worker` at the `while not g3.done(w)` loop and its call to `finish`; `gates/g3.py::done` and `after_first`.
- **What is wrong** — An accepted checkpoint can already satisfy the current stopping condition. The worker then skips all ticks and calls the writer without either new ownership guard. In particular, `ORIGINS_AFTER_FIRST` can be shortened without changing the recorded model-parameter digest.
- **Why it matters** — A manually reused pre-fix checkpoint can still produce a completed record with zero invariant failures. The official fresh workflow starts with an empty checkpoint directory and only passes artifacts forward within the new run.
- **How sure** — Certain for manual continuation with an already-satisfied stopping condition.
- **How to see it** — On `d9fce55`, use the real fission transfer to strand 12 people in the row of a retained seat. Save at year 1 under a two-year stopping window, with a matching archive SHA-256, stage fingerprint and parameter digest in the sidecar. Run the current worker on that pair with a one-year window. It accepts the archive and writes `completed`, zero invariant failures, 60 people and 48 speakers. The fixture uses a short constructed history, with the real save, resume and record writer.

## 2. An invalid negative owner ID can still credit the wrong band

- **Where** — `origins/sim/groups.py::live_sizes`, at `pos[G.band[rows]]`.
- **What is wrong** — The guard checks the mapped living position after indexing. A stored group owner ID of `-1` indexes the last element of `pos`. It yields a valid living position if the last issued band is alive.
- **Why it matters** — A malformed saved group row can still inflate an unrelated band's population before the tick observer catches the invalid ID. The fission fault produced a valid ID for an ended band, which the new guard rejects.
- **How sure** — Certain for the malformed owner. I found no normal fission or merge path that writes that ID to an active row.
- **How to see it** — Fold the first band in a world with three living bands of 30 people. Set that group's stored band ID to `-1`, then round-trip the save. On main, `live_sizes()` returns `[0, 30, 60]` and the later tick check records the ownership failure. Validate the stored band ID before using it as a NumPy subscript.

## Checked and sound

- **Retained seat and final season.** I injected the old post-fission state with and without a retained seat. Both states triggered the intended `RuntimeError` in `live_sizes` and the ownership invariant in `observe.end_tick`. A final-season observation written by `g4.finish` carries the failure into the record. G4a check 8 fails on any such count. An active but empty row of an ended band contributes zero and leaves both checks clear.
- **Real transfer and healthy replay.** The donor transferred 12 people into the empty recipient in both seat variants. The recipient lived, births passed and the record had zero invariant failures. The 30-year folded-group control reproduced digest `cfe46742c9480c536437`. All ten focused regression and replay tests passed on `8750f3e`.
- **Fresh roster.** The planner emits 50 main histories and 50 across the four arms. The first workflow stage has no checkpoint download, and later stages take checkpoints from that workflow run. This verifies the planned route. No relaunch was started in this recheck.
- **Historical evidence.** The G3 speaker gap is compatible with two orphan people at a sampled date. It gives no bound on earlier affected ticks or histories, so the claim that the fault was too small to move any verdict is stronger than the records support. The recheck found no demonstrated verdict change and leaves Ben's G3 closure in place. Pilot 9's report has no population series. GitHub still lists checkpoint entries for stages 14 and 15, but their contents were unavailable for this recheck, so an orphan count remains unverified. [Pilot 9 artifacts](https://github.com/b392da-sketch/origins/actions/runs/46248624927)
