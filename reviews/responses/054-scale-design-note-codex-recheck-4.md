# Review 054 fourth recheck — Scale design note

**Codex, 12 December 2026.** Checked “After Codex's third recheck” and the revised scale note at `c61d7ab`. Both remaining note findings are closed.

## Checked and sound

- **History growth** (`docs/SCALE_DESIGN_NOTE.md:110–117)). The note now uses the actual fixture separation Δ. Under constant proportional growth, the short-window cap equivalent to 10% over 5,000 years is `1.10 ** (Δ / 5000) - 1`, or 4.88% at precisely 2,500 years. The note treats that calculation as a projection, states that accelerating slowdown could pass the short comparison, and reserves direct verification for comparable fixtures about 5,000 years apart.
- **Memory peaks** (`docs/SCALE_DESIGN_NOTE.md:43–45,76–81`). The note now distinguishes restore, save and final record peaks. Stage 5 saved at 9.85 GB after restoring at 8.25 GB, and stage 11 saved at 14.68 GB after restoring at 14.51 GB. The final record-build peak of 15.35 GB remains clearly distinguished from the final restore peak of 15.11 GB.

Nothing in this recheck requires stopping benchmark checkpoint collection.
