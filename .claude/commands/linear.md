---
description: Look up a Linear ticket and implement it on a new branch, through to a reviewed PR
argument-hint: <ticket, e.g. ALG-123>
---

The ticket is: $ARGUMENTS

Access Linear and look up the given ticket. Then, on a new branch from main
(in this repo), implement the ticket. If it requires multiple stages, break it
into stages and commit after each one. Otherwise, when you're finished and the
tests pass, push the branch and cut a PR. Then monitor for Greptile comments,
and if there are any, address them.

## Reaching Linear

Use Linear's tools if this session has them. Otherwise use its GraphQL API
(`https://api.linear.app/graphql`) with the key in `LINEAR_API_KEY`, which is
in the repository's `.env` file. The key belongs to one workspace, which is
the one the ticket is looked up in: no workspace is named here. Load it into the environment of the one
command that needs it (`set -a; . ./.env; set +a`); never print it, never
write it anywhere else, and never commit `.env`.

If no ticket was given, or the ticket cannot be found, say so and stop.
