#!/bin/sh
# watch-pr.sh PR [MINUTES]: wait until the checks of a pull request have
# finished and Greptile has reviewed its last commit, then print a short
# account: the checks by outcome, the first failing line of each failed job,
# and Greptile's comments on the last commit.  Run it in the background, from
# the main checkout (a worktree may be removed while it waits), once for each
# push.  It prints nothing while it waits, so it costs nothing to wait for.
set -u
pr="${1:?usage: watch-pr.sh PR [MINUTES]}"
minutes="${2:-40}"
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner) || exit 1
sha=$(gh pr view "$pr" --json headRefOid -q .headRefOid) || exit 1
reviews() {
  gh api "repos/$repo/pulls/$pr/reviews" \
    -q "[.[] | select(.user.login|test(\"greptile\")) | select(.commit_id==\"$sha\")] | length"
}
sleep 90
tries=$((minutes * 2))
i=0
reviewed=0
while [ "$i" -lt "$tries" ]; do
  pending=$(gh pr checks "$pr" 2>&1 | grep -c pending)
  reviewed=$(reviews)
  # Greptile does not review every push: after a third of the wait, the checks alone are enough.
  if [ "$pending" = "0" ] && { [ "$reviewed" != "0" ] || [ "$i" -gt $((tries / 3)) ]; }; then break; fi
  sleep 30
  i=$((i + 1))
done
echo "commit $(printf %.8s "$sha"): Greptile reviews of it: $reviewed"
gh pr checks "$pr" 2>&1 | awk -F'\t' '{print $1 ": " $2}' | sort | uniq -c
gh pr checks "$pr" 2>&1 | awk -F'\t' '$2=="fail" {print $1 "\t" $4}' | while IFS="$(printf '\t')" read -r name url; do
  job=$(printf %s "$url" | grep -o 'job/[0-9]*' | cut -d/ -f2)
  [ -n "$job" ] || continue
  echo "FAILED JOB $name:"
  gh run view --job "$job" --log-failed 2>/dev/null | cut -f3- \
    | grep -E "FAILED|p99 over|SMOKE-RESULT \{\"ok\"|^.{29}E  |error:" | cut -c30-260 | head -5
done
echo "GREPTILE COMMENTS ON THIS COMMIT:"
gh api "repos/$repo/pulls/$pr/comments" \
  -q ".[] | select(.user.login|test(\"greptile\")) | select(.original_commit_id==\"$sha\") | \"#\(.id) \(.path):\(.line) \(.body)\"" \
  | cut -c1-2000
