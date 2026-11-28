---
description: Look up a Linear ticket and implement it in a new worktree, through to a reviewed PR
argument-hint: <ticket, e.g. ALG-123>
---

The ticket is: $ARGUMENTS

Access Linear and look up the given ticket. Then, in a new worktree made from
main (of this repo), implement the ticket. If it requires multiple stages,
break it into stages and commit after each one. Otherwise, when you're
finished and the tests pass, push the branch and cut a PR. Then monitor for
Greptile comments, and if there are any, address them.

## Reaching Linear

Use Linear's tools if this session has them. Otherwise use its GraphQL API
(`https://api.linear.app/graphql`) with the key in `LINEAR_API_KEY`, which is
in the `.env` file of the main checkout (it is not in a worktree: the file is
not tracked). The key belongs to one workspace, which is the one the ticket
is looked up in: no workspace is named here. Load it into the environment of
the one command that needs it (`set -a; . /path/to/main/checkout/.env; set +a`);
never print it, never write it anywhere else, and never commit `.env`.

If no ticket was given, or the ticket cannot be found, say so and stop.

## The worktree

Do the work in a worktree of its own, not in the main checkout, which is left
on whatever branch it is on with whatever is in it.

- Fetch first, and make the worktree from `origin/main` with a new branch
  named for the ticket: `git fetch origin`, then
  `git worktree add ../neomacs-<ticket> -b <ticket>-<a-few-words> origin/main`
  (lower case, for example `../neomacs-alg-123` and `alg-123-fix-tab-order`).
  If that directory or branch is there already, the ticket was started
  before: go on in it, and do not make another.
- Every command, edit, commit and push for the ticket is run in the worktree.
- A new worktree has only what is tracked. It has no `.venv` and no
  `frontend/node_modules`:
  - Python: use the main checkout's interpreter on the worktree's code, with
    `PYTHONPATH` set to the worktree, for example
    `PYTHONPATH="$PWD" /path/to/main/checkout/.venv/bin/python -m pytest -q`.
    The same goes for ruff and the `neomacs.tools` checks.
  - Frontend: run `npm ci` in the worktree's `frontend/` before `npm run
    typecheck`, `npm test` or `npm run smoke`.
- Leave the worktree in place when the PR is open: review comments are
  addressed in it. Say where it is in the final report. It is removed
  (`git worktree remove`) only once the PR has been merged, or when asked.
