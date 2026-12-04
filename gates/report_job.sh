#!/bin/bash
# The gate's report and publication, from the stages' results downloaded into ./artifacts (the workflow's report job).
# Usage: gates/report_job.sh REQUEST          env: REPO (results branch remote), RUN_ID, SHA; REHEARSAL=1 measures
# the whole path without pushing (profile.yml; Codex's recheck of review 049, finding 2).
# The report reads only the records: the files beside them stay in the stages' companions-* artifacts, which the
# download skips (recheck of review 049, finding 1). Free disk is printed at each phase, and a push larger than
# GitHub allows (2 GB) is refused before it is tried.
REQ=$1
RC=0
# the report's mapped tables and rows waiting on disk go to whichever disk has more room (as run_job.sh)
free_gb() { df -P --block-size=1G "$1" 2>/dev/null | awk 'NR==2{print $4}'; }
if [ -d /mnt ] && sudo -n true 2>/dev/null && mountpoint -q /mnt && [ "$(free_gb /mnt)" -gt "$(free_gb /tmp)" ]; then
  sudo mkdir -p /mnt/origins-tmp && sudo chown "$(id -u)" /mnt/origins-tmp && export TMPDIR=/mnt/origins-tmp
fi
export ORIGINS_SPILL_DIR=${ORIGINS_SPILL_DIR:-${TMPDIR:-/tmp}}
export ORIGINS_MEMGUARD=1                     # the report's memory and place every minute, on stderr
phase() { echo "== $1"; df -h / "${TMPDIR:-/tmp}" | sed 's/^/disk: /'; free -g | sed -n 2p | sed 's/^/memory: /'; }
phase "results downloaded: $(du -sh artifacts 2>/dev/null | cut -f1)"
export ORIGINS_PARAMS=$(python3 -c "import json;print(json.dumps(json.load(open('$REQ')).get('params',{})))")
GATE=$(python3 -c "import json;print(json.load(open('$REQ'))['gate'])")
LABEL=$(python3 -c "import json;print(json.load(open('$REQ'))['label'])")
rm -rf gates/results_$GATE && mkdir -p gates/results_$GATE
# two artifacts holding a file of the same name would overwrite one another: stop instead (review 046, 5)
DUPS=$(find artifacts \( -name 'run_*.json' -o -name 'groups_*.json' \) -not -path '*/ckpt*' -not -path '*/companions-*' -printf '%f\n' | sort | uniq -d)
# moved, not copied: one copy of each record on disk (recheck of review 049, finding 2)
find artifacts \( -name 'run_*.json' -o -name 'groups_*.json' \) -not -path '*/ckpt*' -not -path '*/companions-*' -exec mv -f {} gates/results_$GATE/ \;
rm -rf artifacts
cp "$REQ" gates/results_$GATE/request.json      # the report checks the roster against it (review 037)
phase "records in place: $(du -sh gates/results_$GATE | cut -f1)"
python -m gates.$GATE report > report.md || RC=$?
[ $RC = 0 ] || echo "report exit code $RC (3: requested histories missing; otherwise the report failed)" >> report.md
if [ -n "$DUPS" ]; then echo "**Result files found in more than one artifact (not a verdict):** $DUPS" >> report.md; RC=6; fi
phase "report written"
cp "$REQ" request.json
# publish from a separate clean clone of the results branch (the main checkout has local changes)
rm -rf pub
if [ "${REHEARSAL:-0}" != 1 ] && git ls-remote --exit-code --heads "$REPO" gate-results >/dev/null; then
  git clone -q --depth 1 --branch gate-results "$REPO" pub
else
  mkdir pub && git -C pub init -q && git -C pub checkout -q -b gate-results
  [ -n "$REPO" ] && git -C pub remote add origin "$REPO"
fi
rm -rf pub/results/$LABEL && mkdir -p pub/results/$LABEL
cp report.md request.json pub/results/$LABEL/
# every record compressed (the reports read .json.gz): git refuses files over 100 MiB, and one push may carry at
# most 2 GB (Codex review 037, finding 3; recheck of review 049, finding 2)
# Every step's status is checked: a failed gzip once left a cut file committed with the job green (Codex's second
# recheck of review 049, finding 1), so each compressed record is also tested whole before anything is committed.
BAD=""
for F in gates/results_$GATE/*.json; do
  case "$(basename "$F")" in
    run_*) G=pub/results/$LABEL/$(basename "$F").gz
           { gzip -6 -c "$F" > "$G" && gzip -t "$G"; } || BAD="$BAD $(basename "$F")" ;;
    *) cp "$F" pub/results/$LABEL/ || BAD="$BAD $(basename "$F")" ;;
  esac
done
if [ -n "$BAD" ]; then
  echo "not published: these files could not be written whole:$BAD" | tee -a report.md; exit 8
fi
if find pub/results/$LABEL -size +95M | grep -q .; then
  echo "not published: a record is over 95 MiB even compressed (git refuses files over 100 MiB)" | tee -a report.md
  exit 4
fi
echo "run ${RUN_ID:-} commit ${SHA:-}" > pub/results/$LABEL/RUN.txt
NEW=$(du -sb pub/results/$LABEL | cut -f1)
phase "results to publish: $((NEW / 1048576)) MiB"
cd pub
git config user.name "origins-gate"
git config user.email "origins-gate@users.noreply.github.com"
git add -A results/$LABEL && git commit -qm "Gate results: $LABEL (run ${RUN_ID:-})" \
  || { echo "not published: the results could not be committed" | tee -a ../report.md; exit 8; }
# the push's size: the new objects, already compressed (gzip), so git's pack is about their size. The pipeline's
# status is every command's, so a failed pack is not read as an empty one (second recheck of 049, finding 1)
PACK=$(set -o pipefail; git rev-list --objects -1 HEAD -- results/$LABEL | git pack-objects --stdout -q | wc -c) \
  && [ "${PACK:-0}" -gt 0 ] \
  || { echo "not published: the push's size could not be measured" | tee -a ../report.md; exit 8; }
echo "push of about $((PACK / 1048576)) MiB"
if [ "$PACK" -gt 1900000000 ]; then
  echo "the results are too large for one push to GitHub (2 GB): not published" | tee -a ../report.md; exit 7
fi
if [ "${REHEARSAL:-0}" = 1 ]; then echo "rehearsal: not pushed"; exit $RC; fi
../gates/push_results.sh || RC=5          # not published: the job fails (review 046, finding 7)
exit $RC
