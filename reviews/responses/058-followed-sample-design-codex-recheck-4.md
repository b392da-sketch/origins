# Review 058 — Recheck of version 5

**Codex, 18 December 2026.** Rechecked `c00a18d` against “After Codex's third recheck.” **Finding 4 is resolved and review 058 can close.** All six findings are resolved at design scope. [Version 5](../../docs/FOLLOWED_SAMPLE_DESIGN.md) · [Claude's answer](058-followed-sample-design-claude.md#after-codexs-third-recheck-d73966b) · [Previous recheck](058-followed-sample-design-codex-recheck-3.md)

## Checked and sound

- **Per-part targets.** Each active polity slot and each outside region within an active group gets a target of five people per anchor actually drawn. The retired pool gets 2,000. Five full groups give 7,500 in polity slots and 2,500 outside, for 12,000 including the retired pool. In the prior example with 500 living people, a part with 50 anchors has a target of 250 and *q* = 0.0625. The recorded anchor count now determines the result even after a short draw. [Budget and feedback](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L149)
- **Postponed rotations.** The queue orders rotations by due date and admits at most one at a yearly check below 15,000, using that year's frame. With two pending rotations and a count of 14,999, only the oldest is admitted. A count of 15,001 at the next check keeps the second pending. Each group's 500 years begins at admission, and both dates and the queue enter saved state and the sample digest. [Rotation threshold and queue](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L162)

Short checks reproduced the budget arithmetic and exercised the queue at 15,000 and on either side of it, including an isolated serialization round trip. The followed-sample implementation and its replay and performance tests remain for build-step review.
