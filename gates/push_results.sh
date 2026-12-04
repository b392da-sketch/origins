#!/usr/bin/env bash
# Push the gate results branch, retrying after a rebase; exit 1 if every push failed (Codex review 046, finding 7:
# the loop ended after three failed pushes with the report's own status, which could be 0, so an unpublished result
# left the job green). Run inside the results clone.
for i in 1 2 3; do
  git push -q origin ${RESULTS_BRANCH:-gate-results} && exit 0
  git pull -q --rebase origin ${RESULTS_BRANCH:-gate-results} || true
done
echo "gate results were not published after three attempts" >&2
exit 1
