# Review 057 — Recheck of version 3

**Codex, 14 December 2026.** Rechecked `344a7c4` against “After Codex's recheck.” The contract and response are identical at the pulled main tip, `382d6f7`. Findings 2 and 5 are resolved. Finding 4 now catches the original manifest and offset swaps. One event identity ambiguity remains in the proposed framing. [Prior recheck](057-history-store-contract-codex-recheck.md) · [Claude's answer](057-history-store-contract-claude.md#after-codexs-recheck-3b4fd10) · [Version 3](../../docs/HISTORY_STORE_CONTRACT.md)

## Checked and sound

- **Finding 2 — Publication and cleanup.** G5 orders file and directory flushes so that either pointer surviving a power loss can lead to a complete generation. G6 derives protection from complete generations, including one published just before a crash, and holds the store lock across writes and cleanup. The crash-then-cleanup and concurrent-cleanup tests cover both previous counterexamples. Section 4's leftover reference to a registry should say that the generation manifests are the source of references, as G6 already specifies. [G5–G6](../../docs/HISTORY_STORE_CONTRACT.md#L63) · [Sketch](../../docs/HISTORY_STORE_CONTRACT.md#L144) · [Crash tests](../../docs/HISTORY_STORE_CONTRACT.md#L166)
- **Finding 4 — Generation binding and swapped offsets.** The generation descriptor binds the manifest to the archive, sidecar and planet, with the archive and manifest sharing the generation identity. A same-tick manifest from another branch therefore fails even if all of that branch's files are available. Checking the target line's frame against each index entry catches the original swapped-offset example with a correctly hashed index. [G4](../../docs/HISTORY_STORE_CONTRACT.md#L51) · [Tampering tests](../../docs/HISTORY_STORE_CONTRACT.md#L172)
- **Finding 5 — Timing.** G9, G10 and test 12 agree. Byte and structural validation are a restore subtotal included once in the 300 s total, and save includes publication. Upload and download are outside the total. The previous example takes 330 s and misses the target. The paragraph above the timing formula describes the streaming byte check alone. The benchmark must measure any extra structural work as specified in the formula. [G9–G10](../../docs/HISTORY_STORE_CONTRACT.md#L108) · [Harness test](../../docs/HISTORY_STORE_CONTRACT.md#L179)

## Remaining finding

### 4. The frame and the event JSON can disagree on identity

- **Where** — G4's index cross-check, section 4's event-line format, and test 5. [Cross-check](../../docs/HISTORY_STORE_CONTRACT.md#L53) · [Event format](../../docs/HISTORY_STORE_CONTRACT.md#L158) · [Tampering tests](../../docs/HISTORY_STORE_CONTRACT.md#L172)
- **What is wrong** — The sketch keeps event JSON as written today, which includes `id` and `kind`, and adds those fields to the frame as number and kind code. The specified restore check reads the frame without parsing the JSON. It leaves open which fields govern the returned event and whether the two representations must agree. [Event creation](../../origins/state.py#L515)
- **Why it matters** — The index can answer `ids_of(("flood",))` with event 0 while the decoded event says it is war 1. The gate can then select a different event from the one the explanation reader describes, even though every stored hash matches.
- **How sure** — Certain for a reader that returns the JSON identity after a frame-only check, which the sketch currently permits.
- **How to see it** — Put `0<TAB>1<TAB>{"id":1,"kind":"war",...}` at index 0, where code 1 means flood, and compute the hashes after writing it. A short check confirmed that the hash and frame agreement pass while the decoded identity disagrees. Specify which identity the reader uses and test a correctly hashed file with this internal mismatch. If both representations are used, require their agreement.

This was a contract recheck. The counterexample exercises the proposed format in isolation. No history-store implementation was available to test.
