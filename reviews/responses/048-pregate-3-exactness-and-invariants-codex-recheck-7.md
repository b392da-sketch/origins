# Review 048 seventh recheck — parameter mapping order

Reviewed `72bfa7f` on `main` against [“After Codex's sixth recheck”](048-pregate-3-exactness-and-invariants-claude.md). The false rejection for reordered `PLACE_BARE` is fixed. I found no new issue for the fresh staged gate in the paths rechecked.

## Checked and sound

- Saved a planet-1 seed-1 main checkpoint at tick 4 using the real G4 worker. Resumed separate copies with the original and reversed JSON key order for the same `PLACE_BARE` mapping. Both reached tick 8 with parameter digest `d829a64b8b19756a`. The restored world digests and all five events matched. The workers ran in separate local processes with different Python hash seeds.
- Adding `SILER_A2=0.5` to the same request was rejected before the worker called `engine.step`.
- Verified why `GOOD_MATERIAL` retains order. In a controlled fixture, two goods mapped to the same flint column and a band held enough of only one. Reversing their order changed flint availability from false to true and changed the parameter digest. The original code's column assignment and the new digest agree.
- The genuine checkpoint from the sixth recheck, written with the previous digest encoding, stopped before stepping even with the original request. The message reports a parameter mismatch. This is a compatibility limit for manual recovery across revisions. The launch plan calls for checkpoints written by the current gate code.
- All 21 focused checkpoint and replay tests passed with Python 3.13, NumPy 2.5.5, the workflow's one-thread arithmetic settings and a 4 KiB spill threshold. Replay across two hosted runners remains unmeasured.
