"""Look up a Linear ticket, or fetch a file attached to one.

    linear_ticket.py ALG-123            the ticket: its title, state, text and comments
    linear_ticket.py --file URL PATH    save an attachment (uploads.linear.app) at PATH

The key is read from LINEAR_API_KEY in the environment and is never printed.
Run it with the key loaded for this one command:

    ( set -a; . /path/to/main/checkout/.env; set +a
      python3 -I .claude/scripts/linear_ticket.py ALG-123 )
"""

import json
import os
import sys
import urllib.request

API = "https://api.linear.app/graphql"
QUERY = (
    '{ issue(id: "%s") { identifier title description state { name } url'
    " comments { nodes { body } } } }"
)


def main(argv: list[str]) -> int:
    key = os.environ.get("LINEAR_API_KEY")
    if not key:
        print("LINEAR_API_KEY is not set", file=sys.stderr)
        return 2
    if len(argv) == 3 and argv[0] == "--file":
        if not argv[1].startswith("https://uploads.linear.app/"):
            print("only files at uploads.linear.app are fetched", file=sys.stderr)
            return 2
        request = urllib.request.Request(argv[1], headers={"Authorization": key})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
        with open(argv[2], "wb") as out:
            out.write(data)
        print(f"{len(data)} bytes written to {argv[2]}")
        return 0
    if len(argv) != 1 or not argv[0].replace("-", "").isalnum():
        print(__doc__, file=sys.stderr)
        return 2
    body = json.dumps({"query": QUERY % argv[0].upper()}).encode()
    headers = {"Content-Type": "application/json", "Authorization": key}
    try:
        with urllib.request.urlopen(urllib.request.Request(API, body, headers), timeout=60) as r:
            answer = json.load(r)
    except Exception as error:  # noqa: BLE001 - whatever went wrong, the key is not in it
        print(f"Linear could not be asked: {type(error).__name__}", file=sys.stderr)
        return 1
    issue = (answer.get("data") or {}).get("issue")
    if answer.get("errors") or not issue:
        print(f"no ticket called {argv[0]} was found", file=sys.stderr)
        return 1
    print(issue["identifier"], "|", issue["title"], "|", issue["state"]["name"], "|", issue["url"])
    print(issue["description"] or "")
    for comment in issue["comments"]["nodes"]:
        print("COMMENT:", comment["body"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
