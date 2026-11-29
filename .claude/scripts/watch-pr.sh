#!/bin/sh
# watch-pr.sh PR [MINUTES]: wait until the checks of a pull request have
# finished and Greptile has reviewed its last commit, then print a short
# account: the checks by outcome, the first failing lines of each failed job,
# and Greptile's comments on the last commit.  Run it in the background, from
# the main checkout (a worktree may be removed while it waits), once for each
# push.  It prints nothing while it waits, so it costs nothing to wait for.
#
# It exits 0 with an account that is whole, and 1 when GitHub could not be
# asked for part of it: an account with a part missing is said to be one.
set -u
pr="${1:?usage: watch-pr.sh PR [MINUTES]}"
minutes="${2:-40}"
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner) || exit 1
sha=$(gh pr view "$pr" --json headRefOid -q .headRefOid) || exit 1

# How many reviews Greptile has made of the last commit.  Every page is read:
# a pull request with many reviews has more than one.  Fails if GitHub does.
reviews() {
  found=$(gh api --paginate "repos/$repo/pulls/$pr/reviews" \
    --jq ".[] | select(.user.login|test(\"greptile\")) | select(.commit_id==\"$sha\") | .id") || return 1
  # (`grep -c` exits with 1 when it counts none, which is an answer here.)
  printf '%s\n' "$found" | grep -c . || true
}

# The checks, one to a line.  `gh pr checks` exits with 1 when a check has
# failed and 8 when one is pending, and those are answers; anything else, or
# nothing printed, is a failure to ask.
checks() {
  listed=$(gh pr checks "$pr" 2>/dev/null)
  code=$?
  case "$code" in 0 | 1 | 8) ;; *) return 1 ;; esac
  [ -n "$listed" ] || return 1
  printf '%s\n' "$listed"
}

sleep 90
tries=$((minutes * 2))
i=0
reviewed=0
while [ "$i" -lt "$tries" ]; do
  i=$((i + 1))
  # A request that fails is asked again at the next turn, and never taken for "nothing pending".
  if listed=$(checks) && count=$(reviews); then
    reviewed=$count
    pending=$(printf '%s\n' "$listed" | awk -F'\t' '$2=="pending"' | grep -c . || true)
    # Greptile does not review every push: after a third of the wait, the checks alone are enough.
    if [ "$pending" = "0" ] && { [ "$reviewed" != "0" ] || [ "$i" -gt $((tries / 3)) ]; }; then break; fi
  fi
  sleep 30
done

status=0
echo "commit $(printf %.8s "$sha"): Greptile reviews of it: $reviewed"
if listed=$(checks); then
  printf '%s\n' "$listed" | awk -F'\t' '{print $1 ": " $2}' | sort | uniq -c
  printf '%s\n' "$listed" | awk -F'\t' '$2=="fail" {print $1 "\t" $4}' | while IFS="$(printf '\t')" read -r name url; do
    job=$(printf %s "$url" | grep -o 'job/[0-9]*' | cut -d/ -f2)
    [ -n "$job" ] || continue
    echo "FAILED JOB $name:"
    gh run view --job "$job" --log-failed 2>/dev/null | cut -f3- \
      | grep -E "FAILED|p99 over|SMOKE-RESULT \{\"ok\"|^.{29}E  |error:" | cut -c30-260 | head -5
  done
else
  echo "THE CHECKS COULD NOT BE READ: this account is not whole"
  status=1
fi
echo "GREPTILE COMMENTS ON THIS COMMIT:"
if comments=$(gh api --paginate "repos/$repo/pulls/$pr/comments" \
  --jq ".[] | select(.user.login|test(\"greptile\")) | select(.original_commit_id==\"$sha\") | \"#\(.id) \(.path):\(.line) \(.body)\""); then
  printf '%s\n' "$comments" | cut -c1-2000
else
  echo "THE COMMENTS COULD NOT BE READ: this account is not whole"
  status=1
fi
[ "$i" -lt "$tries" ] || echo "THE WAIT RAN OUT after $minutes minutes: checks may still be pending"
exit $status
