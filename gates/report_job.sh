#!/bin/bash
# The gate's report and publication, from the stages' results downloaded into ./artifacts (the workflow's report job).
# Usage: gates/report_job.sh REQUEST          env: REPO (results branch remote), RUN_ID, SHA; REHEARSAL=1 measures
# the whole path without pushing (profile.yml; Codex's recheck of review 049, finding 2).
# The report reads only the records: the files beside them stay in the stages' companions-* artifacts, which the
# download skips (recheck of review 049, finding 1). Free disk is printed at each phase, and a push larger than
# GitHub allows (2 GB) is refused before it is tried.
# Publication (Ben, 4 December 2026): the records, compressed, are the assets of a GitHub release for the run
# (tag gate-<label>-<run id>); the report, the request and a manifest of the records (name, bytes, sha256) go to
# the gate-results branch (RESULTS_BRANCH) in git, which stays small. The release is checked whole before git names it.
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
# one release per attempt of the run: a rerun publishes beside an earlier attempt's release and never touches the
# assets an earlier report names (Codex's third recheck of review 049, finding 1)
TAG="gate-$LABEL-${RUN_ID:-local}-${RUN_ATTEMPT:-1}"
echo "$TAG" > release_tag.txt
rm -rf pub rel && mkdir rel
# every record compressed and tested whole before anything is published: a failed gzip once left a cut file
# committed with the job green (Codex's second recheck of review 049, finding 1)
BAD=""
for F in gates/results_$GATE/*.json; do
  case "$(basename "$F")" in
    run_*) G=rel/$(basename "$F").gz
           { gzip -6 -c "$F" > "$G" && gzip -t "$G"; } || BAD="$BAD $(basename "$F")" ;;
  esac
done
if [ -n "$BAD" ]; then
  echo "not published: these records could not be compressed whole:$BAD" | tee -a report.md; exit 8
fi
# a release asset may be at most 2 GiB
if find rel -size +1900M | grep -q .; then
  echo "not published: a record is over 1.9 GB even compressed (a release asset may be at most 2 GiB)" | tee -a report.md
  exit 4
fi
# the manifest: what the release must hold, and what a reader checks a download against
# written by one program that fails on any unreadable file, never a blank digest (fourth recheck of 049)
python3 -m gates.companions manifest rel > records.tsv && [ "$(wc -l < records.tsv)" = "$(ls rel | wc -l)" ] \
  || { echo "not published: the manifest could not be written" | tee -a report.md; exit 8; }
phase "records to publish: $(wc -l < records.tsv) files, $(( $(du -sb rel | cut -f1) / 1048576 )) MiB"
# The release first, so git never names records that are not there. Each round downloads what the release holds
# and checks every asset against the manifest by name, size and sha256 (Codex's third recheck of review 049,
# finding 2: names and sizes alone passed a changed byte); an asset that does not match is deleted, and the
# missing ones are uploaded. Nothing else can name this attempt's release yet, so deleting in it is safe.
if [ "${REHEARSAL:-0}" != 1 ]; then
  R=${GITHUB_REPOSITORY:?}
  ok=0
  for i in 1 2 3 4; do
    gh release view "$TAG" --repo "$R" >/dev/null 2>&1 \
      || gh release create "$TAG" --repo "$R" --target "${SHA:?}" --title "Gate $LABEL, run ${RUN_ID:-}" \
           --notes "The records of gate $LABEL, run ${RUN_ID:-} (attempt ${RUN_ATTEMPT:-1}), commit ${SHA:-}, compressed. The report and records.tsv (sizes and sha256) are in results/$LABEL on the gate-results branch." \
      || continue
    rm -rf back && mkdir back
    gh release download "$TAG" --repo "$R" --dir back >/dev/null 2>&1 || true      # none yet is not an error
    python3 -m gates.companions manifest back > have.tsv || : > have.tsv     # unreadable: nothing counts as held
    if [ -s have.tsv ] && cmp -s records.tsv have.tsv; then ok=1; break; fi
    [ $i = 4 ] && break
    # assets that are not as listed go; listed ones not held whole are uploaded
    for G in $(cut -f1 have.tsv); do
      grep -qxF "$(grep -P "^\Q$G\E\t" have.tsv)" records.tsv && continue
      ID=$(gh api "repos/$R/releases/tags/$TAG" --jq ".assets[] | select(.name == \"$G\") | .id")
      [ -n "$ID" ] && gh api -X DELETE "repos/$R/releases/assets/$ID" >/dev/null || true
    done
    UP=()
    while IFS=$'\t' read -r G _ _; do grep -qxF "$(grep -P "^\Q$G\E\t" records.tsv)" have.tsv || UP+=("rel/$G"); done < records.tsv
    [ ${#UP[@]} -gt 0 ] && { gh release upload "$TAG" "${UP[@]}" --repo "$R" || true; }
  done
  rm -rf back
  if [ $ok != 1 ]; then
    echo "not published: the release $TAG does not hold the records as listed (name, size, sha256) after four checks" | tee -a report.md; exit 9
  fi
  phase "release $TAG holds the $(wc -l < records.tsv) records, each matching the manifest's sha256"
fi
# publish the report from a separate clean clone of the results branch (the main checkout has local changes)
if [ "${REHEARSAL:-0}" != 1 ] && git ls-remote --exit-code --heads "$REPO" ${RESULTS_BRANCH:-gate-results} >/dev/null; then
  git clone -q --depth 1 --branch ${RESULTS_BRANCH:-gate-results} "$REPO" pub
else
  mkdir pub && git -C pub init -q && git -C pub checkout -q -b ${RESULTS_BRANCH:-gate-results}
  [ -n "$REPO" ] && git -C pub remote add origin "$REPO"
fi
rm -rf pub/results/$LABEL && mkdir -p pub/results/$LABEL
cp report.md request.json records.tsv pub/results/$LABEL/ || exit 8
for F in gates/results_$GATE/*.json; do                # the small files beside the records (groups_*), as they are
  case "$(basename "$F")" in run_*|request.json) ;; *) cp "$F" pub/results/$LABEL/ || exit 8 ;; esac
done
printf 'run %s commit %s\nrecords: release %s (gh release download %s --repo %s)\n' "${RUN_ID:-}" "${SHA:-}" \
  "$TAG" "$TAG" "${GITHUB_REPOSITORY:-}" > pub/results/$LABEL/RUN.txt
cd pub
git config user.name "origins-gate"
git config user.email "origins-gate@users.noreply.github.com"
git add -A results/$LABEL && git commit -qm "Gate results: $LABEL (run ${RUN_ID:-})" \
  || { echo "not published: the results could not be committed" | tee -a ../report.md; exit 8; }
if [ "${REHEARSAL:-0}" = 1 ]; then echo "rehearsal: no release and no push"; exit $RC; fi
../gates/push_results.sh || RC=5          # not published: the job fails (review 046, finding 7)
exit $RC
