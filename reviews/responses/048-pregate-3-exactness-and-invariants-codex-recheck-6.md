# Review 048 sixth recheck — model parameters on resume

Reviewed `b57845e` on `main` against [“After Codex's fifth recheck”](048-pregate-3-exactness-and-invariants-claude.md). The original changed-parameter continuation is blocked. The digest can still reject an equivalent request whose nested mapping keys were reordered.

## Checked and sound

- Wrote a genuine planet-1 seed-1 checkpoint at tick 4 using the real G4 worker. Restored it in a separate process with a different Python hash seed and the same configured arithmetic and model. The worker stepped to tick 8 and both stage records carried model digest `0e120dd2721fc366`.
- Restored the original intact tick-4 pair with `SILER_A2=0.5` through `ORIGINS_PARAMS`. The worker rejected the changed model digest before calling `engine.step`. This independently closes the fifth recheck's mortality-override reproduction.
- All 20 focused checkpoint, exactness and replay tests passed with Python 3.13, NumPy 2.5.5, the workflow's one-thread settings and a 4 KiB mapping threshold. The separate processes ran on one host. Pinned replay across hosted runners remains unmeasured.

## Finding

### Reordering an equivalent parameter mapping can stop manual recovery

- **Where** — `gates/g4.py::_params_digest` and `worker`. The sole simulation use of `PLACE_BARE` is a lookup in `origins/sim/places.py`.
- **What is wrong** — The digest uses `repr` for each parameter, so it includes insertion order for nested dictionaries. Two `PLACE_BARE` overrides with the same key/value pairs in different JSON orders produce different digests. Place naming reads `PLACE_BARE` by key, so the reorder preserves its behavior.
- **Why it matters** — A manual recovery can stop after ordinary JSON reformatting even when it uses the same model. The fresh staged workflow reuses the same request, and the approved G4a request contains no parameter overrides.
- **How sure you are** — Certain for the tested mapping and checkpoint. Other mappings may have order-sensitive consumers.
- **How to see it** — Saved the checkpoint with an explicit `PLACE_BARE` override equal to the default. With every other setting fixed, kept the same keys and values and reversed their order inside the JSON override. The worker rejected it before stepping, reporting model digests `0e120dd2721fc366` and `0a5d286b59d206b7`. The intact pair resumed with the original key order.
