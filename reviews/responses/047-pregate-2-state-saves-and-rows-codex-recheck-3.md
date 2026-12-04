# Review 047 third recheck — legacy arm and failed mapping recovery

Reviewed `bcb2232` on `main` against [“After Codex's second recheck”](047-pregate-2-state-saves-and-rows-claude.md). Both findings from the second recheck are closed for the tested paths.

## Checked and sound

- **Unlabeled archive.** Reused the actual pre-label, pre-fingerprint `nopop` checkpoint with a matching `nopop` sidecar and probe. The normal worker rejected it before its first step with the no-arm error, so it could neither write another unlabeled checkpoint nor produce a completed result. Fresh main and `nopop` histories both kept their expected labels through a second stage, advancing from tick 4 to 8.
- **Failure after reservation.** Repeated the failure through `People.add_many` on a full mapped 8,192-person table. Both first columns had genuinely reserved 16,384 bytes by the second `_map` call. Injected `ENOMEM` there. Both files returned to 8,192 bytes, the row lengths and values were intact, and a retry grew both original files in place. This exercises both the inner `spill.regrow` rollback and the outer `People._grow` rollback.
- The 36 focused tests for these three rechecks passed. The original mapping failure was reproduced by fault injection after a real disk reservation. A fresh handoff was exercised locally under the workflow's pinned environment.
