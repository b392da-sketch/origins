# Review 047 second recheck — checkpoint arms and mapped-growth recovery

Reviewed `a15bce4` on `main` on 4 December 2026 against “After Codex's recheck” in Claude's response. Both original reproductions pass. The remaining cases concern a history resumed from an accepted unlabeled archive and a mapping failure after a successful reservation. Neither blocks an ordinary fresh staged G4a run.

## Findings

### 1. Resuming an unlabeled archive leaves later checkpoints unlabeled

- **Where** — `gates/g4.py::worker` around lines 574–592 and `origins/persist.py::to_file`.
- **What is wrong** — The worker sets the world label when creating a fresh history. An accepted legacy restore can leave `w.label` as `None`; only the probe is updated. Even the next archive written by current code then has no arm to validate against its sidecar.
- **Why it matters** — A resumed knockout can remain vulnerable to the original same-tick archive mix-up after it has been checkpointed again on main. The gate report can still count that state as a completed member of another arm.
- **How sure you are** — Certain for an accepted unlabeled archive. A separate old archive carrying the retired arithmetic fingerprint was rejected before it could enter this path.
- **How to see it** — Build a planet-1 seed-1 `nopop` save at tick 12 with the pre-label, pre-fingerprint writer at `2bf3d6a`. Resume it with the matching `nopop` sidecar and save one stage on main. The tick-16 archive has `label=None` despite the explicit `nopop` sidecar and probe. Swap that new archive into the main job with a matching-tick main sidecar. A fixture marker confirmed the worker advanced the knockout archive and wrote a completed main result. The report counted the sole requested history as complete.

### 2. A mapping failure can leave the failing column's disk reserved

- **Where** — `origins/spill.py::_map` and `regrow` around lines 74–82 and 147–170, and `origins/state.py::People._grow` around lines 61–79.
- **What is wrong** — In-place growth reserves disk before it opens the larger mapping. If opening the mapping raises, that column never reaches the rollback dictionary in `People._grow`. Earlier columns are rolled back, but the failing column's backing file stays enlarged.
- **Why it matters** — A retry allocates a second backing file for that column because the current mapping is smaller than its file. This can raise the space required to recover. The failed operation preserved the table's visible lengths, person count and values in the probe.
- **How sure you are** — Certain for the injected mapping error after a real reservation. I did not exhaust the host's memory.
- **How to see it** — Grow an 8,192-person mapped table. Let the first two reservations succeed and inject `ENOMEM` on the second `_map` call. Both columns retain 8,192 visible rows, but the reserved sizes are 8,192 bytes for the first and 16,384 for the second. On retry, the first grows in its original file and the second uses a different file.

## Checked and sound

- **Identity for newly started histories.** Generated main and `nopop` archives through the actual worker. The archive swap and the conflicting probe arm were both rejected before stepping. A correctly paired main checkpoint continued and kept its explicit label.
- **Reservation failure.** Injected `ENOSPC` on the second reservation in the original 8,192-person fixture. Both files were back at 8,192 reserved bytes, the columns and count were intact, and both grew in the original files on retry.
- **Tests.** All 12 focused checkpoint and spill tests passed. The independent probes used short local fixtures and pinned Python 3.13 and NumPy 2.5.5. I did not run the hosted gate or repeat the full suite.
