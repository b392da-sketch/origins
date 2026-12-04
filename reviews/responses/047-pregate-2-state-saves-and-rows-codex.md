# Review 047 — State, saves and per-band rows

Reviewed `2bf3d6a..6a27d96` on `main`, 3 December 2026.

**Block staged G4a on checkpoint identity validation.** Finding 1 can yield a completed result for the wrong seed. Finding 2 blocks resuming from the affected checkpoint directory after a failed handoff, even though the current tick guard prevents a wrong verdict in that case. Finding 3 affects recovery in the same process after disk exhaustion. Finding 4 needs gate-scale measurement in review 049. The short and busy ordinary replays matched. Review 046's pending measurement issues are outside this review.

## Findings

### 1. A checkpoint can finish under the wrong seed

- **Where** — `gates/g4.py::worker` around lines 539–555 and its call to `finish`, `origins/persist.py::from_file`.
- **What is wrong** — The worker checks the world and sidecar ticks and the arithmetic fingerprint. It does not check the loaded world's seed pair against the requested job. It builds the final record under the requested seed pair, even when the state came from a different history.
- **Why it matters** — A mixed-up checkpoint can be accepted as a completed member of the roster. The report cannot distinguish the relabelled result from the requested history.
- **How sure you are** — Certain. This requires mispaired inputs. The ordinary staged replay used the correct files and matched.
- **How to see it** — Checkpoint a real planet-1, run-seed-2 world at year 2 under the `w1_s1` stem with a matching-tick sidecar and the pinned arithmetic. Give the fixture a synthetic year-zero first village and request seed 1 with a target of year 3. The actual G4 worker advanced the restored seed-2 world and wrote a completed `run_w1_s1.json` claiming seed 1. A same-tick sidecar from a different history would likewise pass the tick comparison.

### 2. A failed sidecar write can destroy the previous usable checkpoint pair

- **Where** — `gates/g4.py::worker` around lines 580–589, and the checkpoint artifact upload in `.github/workflows/gate.yml`.
- **What is wrong** — The archive is replaced before the sidecar has been written. Failure between those operations leaves the new archive alongside old or partial probes. The tick check added after review 036 correctly refuses that pair, but it cannot restore the archive that was replaced. Failure while writing the archive itself leaves its partial temporary file.
- **Why it matters** — The current directory can lose its last usable pair, and the failing job can upload that directory. The older artifact is the recovery point if it still exists. Retrying simply from the newer files fails.
- **How sure you are** — Certain. I injected `ENOSPC` at both points in the actual G4 worker.
- **How to see it** — Start with matching tick-8 files and force a checkpoint after one year. Fail while writing the temporary ZIP. The prior pair remains bit-identical and a partial `.tmp` is left. Start again from tick 8 but fail opening the sidecar after the ZIP replacement. A retry refuses the tick-12 archive alongside the tick-8 sidecar.

### 3. A failed mapped growth leaves the people table unsafe to retry in place

- **Where** — `origins/state.py::People._grow` and `add_many`, `origins/spill.py::regrow`.
- **What is wrong** — The people table commits each grown column separately. If a later reservation raises, the earlier columns can have the new capacity and the rest the old capacity. `add_many` uses only `len(alive)` to decide whether growth is needed, so a retry can issue a person ID that some columns cannot represent.
- **Why it matters** — A caller that frees disk space and retries in the same world can get an out-of-bounds write, with the issued-person count already advanced. The gate worker currently exits on the original storage failure.
- **How sure you are** — Certain for the injected disk-full case.
- **How to see it** — Fill a four-row `People` table. Fail the second reservation in a multi-column grow. The `alive` column then holds eight rows and `sex` still holds four. A retry of `add_many(1)` returns ID 4 and sets `n=5`. The subsequent write to `sex[4]` raises `IndexError`.

### 4. Log restore still places large decoded arrays beside mapped tables

- **Where** — `origins/sim/polity.py::from_json` and `PolityLog.from_arrays`, `origins/sim/minorlog.py::Table.__init__` and `_whole`.
- **What is wrong** — Polity restore decodes the full integer and float banks together, and widths where present, before copying into newly reserved mappings. Compact-log restore calls `astype(np.int32)` in `_whole` even for a decoded bank already in that dtype, allocating another full integer bank before assigning to the mapping.
- **Why it matters** — The projected eight-million-row polity log alone has 768 MB of decoded integer and float payload before any width column, alongside the mapped destination. This is a payload calculation, not a measured runner RSS peak. Turning on mapping reduces the retained heap but does not remove these restore transients.
- **How sure you are** — Certain about the copies. The runner impact was unmeasured.
- **How to see it** — Instrument `_LazyArrays.__getitem__` and the entry to `PolityLog.from_arrays`. The schema-7 mixed-width fixture has all three decoded arrays alive on entry. Pass a 400,000 by 10 int32 array to `minorlog._whole`. The equal int32 result is disjoint and adds 16 MB.

## Band-row audit

All 31 saved shared arrays use the same growth, initialization, release and reuse mechanism. Disease and partners use separate slot maps. `polity_of`, `polity_via` and `conquered_at` are intentionally dense historical state. I ran a separate fixture that initialized all shared fields before a split and tested inheritance or fill values for every field, then changed seats and reused the released slot.

| State | Checked lifecycle |
|---|---|
| `customs`, `neutral` | Split copies the parent's rows. A join retains the surviving people's identity. Ended polity seats keep the customs row until no living polity names them. |
| `skill`, `farm_share`, `crop_store`, `still_years`, `forage_rr`, `herder_since`, `farm_rr_real`, `farm_rr_cell`, `farm_rr_lost` | Daughters inherit skills, farm share, recent foraging return and herding date. Standing crops move by share. The other recent movement and realized-return rows start at their fills. A whole join preserves the earlier herding date, moves the crop and combines skills. End clears crop and associated land loss before release. |
| `spec`, `tech`, `tech_record`, `tech_scribes`, `tech_prev_prac`, `tech_prev_mats`, `tech_prev_dep`, `tech_prev_wood` | Daughters start without specialists or scribes, and inherit technology, records and prior flags, with scribal writing excluded from their current tech. Whole joins carry technology, records, prior flags and scribes. The polity seat lease preserves specialist values where needed. The transient practised-quality table also uses the slot map and is rebuilt after restore. |
| `goods`, `goods_reached`, `trade_in`, partner links, starts and gift totals | Daughters start with blank holdings and links, then receive a share of goods. Whole joins move stock and receipts. Ending books remaining stock as lost and clears both directions of partnerships, recording the running gifts first. |
| `land_short`, `land_lost_wild`, `land_lost_crop`, `land_crop_acc`, `land_crop_k`, `land_crop_ev`, `land_acc_k`, `land_acc_kev`, `land_acc_ktop` | Land rows initialize at their fills. The linked crop losses move with the crop on both split and join. Seasonal shortfall and wild-loss rows stay with their band. Ending clears crop-loss accounts before release. |
| `dz_imm`, `dz_last` | Daughters inherit both. Joins combine exposure by the transfer rules. Ending folds last circulation into `dz_gone_last` and retires the disease row immediately, along with the partner row, while the shared seat row can survive. |

The seat fixture survived save and restore with its shared rows held and special-purpose rows released. After moving the polity seat, every row in the old slot returned to its fill before reuse. A real group consolidation preserved seeded goods, crops, land losses, receipts, herding dates and scribes. The controlled and busy fixtures exposed no read of a released row.

## Checked and sound

- **Busy replay.** Ran planets 3 and 4 for 200 years each, straight through and with three fast-save restores at years 50, 100 and 150. I seeded group populations and lowered split and folding thresholds to exercise churn. The runs ended at 82,291 and 77,935 people and issued 4,639 and 3,254 band IDs respectively. At each year I checked slot ownership, free-slot fills, live partner and disease rows, the seat lease set and array registration. At every interval the digest, hash of all event JSON, and gate-probe hash matched. The synthetic population initially sat outside the founding accounts, so these long fixtures served for row and replay checks. At the year-150 snapshots I checked that every flagged season had only the fixed seeding offset, balanced the fixture ledger, then replayed ten more years on both planets with zero accounting failures. I had no mature pilot checkpoint to validate at its original scale.
- **Shell handoff.** The real G4 wrapper resumed planet 3 seed 1 at year 2 from a short fixture with a synthetic first-village marker. A single stage and three fresh processes with two checkpoints both completed at year 5. The final records agreed field for field except elapsed time, record-build time and stage environments.
- **Save formats.** I generated schemas 3–6 with their historical writers at `2bf3d6a`, `c9dabbb`, `da1536b` and `05f3bb0`, and schema 7 on the reviewed head. I also loaded both checked-in schema-5 ZIPs. They loaded, round-tripped and continued for two years with matching events and digest between the current-code paths and no accounting failures. The generated fixtures preserved mixed 10- and 12-value polity rows. The checked-in fixtures correctly warned about the Python and NumPy version change.
- **Early saves.** Genuine schema 1 and 2 saves at `5d04b77` and `dac16f8` still fail the planet fingerprint check, as in review 041. With only the fingerprint changed in a scratch copy, schema 1 completed the two-year replay. Schema 2 still failed on the old eight-field language record. The schema parser accepts those version numbers, but those historical saves cannot be used unchanged.
- **Lazy restore and arithmetic.** People restoration requests columns individually, and all decoded people inputs were released by the end of the load. The schema-7 metadata stored the pinned environment and a matching arithmetic fingerprint. The worker rejected an injected archive fingerprint mismatch even with no prior stage fingerprint in the sidecar.
- **Mapped-file lifecycle.** The busy saves exercised live mapped arrays across multiple restores. In an isolated growth fixture, the old view remained valid over its original extent, reservation covered the enlarged file, and finalizers released the mappings after their last views went away. An injected allocation failure leaked no named spill payload. A killed child left an empty spill directory and no spill data pathname. I found no reviewed simulation path that uses a retained view to address the newly grown extent.

The focused row, spill, M0 and workflow suite passed **65 tests** with the spill threshold at 4 KB. Independent probes used Python 3.13 and NumPy 2.5.5 with the gate arithmetic settings.
