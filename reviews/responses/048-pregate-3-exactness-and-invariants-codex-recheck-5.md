# Review 048 fifth recheck — checkpoint archive hashes

Reviewed `01f671e` on `main` against [“After Codex's fourth recheck”](048-pregate-3-exactness-and-invariants-claude.md). The archive hash closes the reported archive/sidecar mix-up. The staged gate uses one request for its continuations. Manual recovery can still change that request's model parameters while supplying a valid pair.

## Checked and sound

- Regenerated the two real planet-1 seed-1, tick-100 main checkpoints with founding-band sizes 30 and 36. Their identities and stage arithmetic matched, and their year-25 forager counts were 122 and 127. Independently hashed the ZIPs and confirmed each newly written sidecar named its own archive. The 30-founder archive with the 36-founder sidecar failed before `engine.step`. The intact 30-founder pair reached tick 104, kept its own count of 122, and wrote a matching new digest.
- Injected a read error while hashing the new temporary ZIP at the end of a continuation. Both files of the previous checkpoint remained byte-for-byte intact and the temporary files were removed.
- All 19 focused checkpoint, arithmetic and replay tests passed on local Python 3.13 with NumPy 2.5.5, the workflow's one-thread settings and a 4 KiB spill threshold. This did not measure the SHA-256 cost on a hosted multi-gigabyte checkpoint or verify replay across two hosted runners.

## Finding

### Manual resume still accepts changed request parameters

- **Where** — `gates/run_job.sh` exports `ORIGINS_PARAMS` from the supplied request. `gates/g4.py::worker` applies it on entry and validates the checkpoint pair without comparing those overrides. `origins/persist.py::environment` fingerprints runtime arithmetic.
- **What is wrong** — A valid archive hash establishes which archive goes with the probe. A manual resume can still supply different model overrides from those used to produce that archive and probe, and the worker accepts the pair as the same history.
- **Why it matters** — Restoring with a different request can combine observations made under the old model parameters with new simulation under the changed parameters. The normal staged workflow uses the same request throughout. The demonstrated gap is in manual recovery.
- **How sure you are** — Certain for the local controlled case. The parameter change was deliberate to make the divergence visible, and I did not observe it in a hosted stage.
- **How to see it** — Restored two copies of the same intact tick-100 baseline pair. One continuation used the original overrides. The other added `SILER_A2=0.5` through the ordinary `ORIGINS_PARAMS` path. Both completed to tick 104 and wrote matching archive hashes with the same arithmetic fingerprint. Both carried the year-25 probe from the identical starting checkpoint. The populations at tick 104 were 124 and 66 respectively.
