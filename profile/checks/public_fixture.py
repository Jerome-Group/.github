#!/usr/bin/env python3
"""Deterministic GraphQL transport for the public collector and workflow."""

import json
import os
from pathlib import Path
import sys

ORG = "Jerome-Group"
TITLE = "Paper & Ink [v2]"
PAYLOADS = frozenset(
    {
        "README.md",
        "snapshot.json",
        "world.svg",
        "world-mobile.svg",
        "activity.svg",
        "assistance.svg",
        "calendar.svg",
        "counters.svg",
        "languages.svg",
    }
)


def repository(name, *, visible=True, owner=ORG):
    return {
        "nameWithOwner": f"{owner}/{name}",
        "isPrivate": not visible,
        "owner": {"login": owner},
    }


def aggregate():
    row = {"files": 1, "code": 7, "blank": 0, "comment": 2}
    return {
        "schema": 1,
        "repository_count": 2,
        "updated": "2026-01-05T12:00:00Z",
        "by_language": {"Ink & Paper": row.copy()},
        "totals": row.copy(),
    }


def issue(name, number=1):
    return {
        "number": number,
        "id": f"{name}-{number}",
        "title": TITLE,
        "createdAt": "2026-01-03T00:00:00Z",
        "closedAt": "2026-01-05T00:00:00Z",
        "closed": True,
        "url": f"https://github.com/{ORG}/{name}/issues/{number}",
    }


def page(items, cursor):
    offset = int(cursor or 0)
    return {
        "nodes": items[offset : offset + 1],
        "pageInfo": {
            "hasNextPage": offset + 1 < len(items),
            "endCursor": str(offset + 1),
        },
    }


def response(query, variables, state, case="stable"):
    cursor = variables.get("cursor")
    if "organization(" in query:
        if "privacy:PUBLIC" not in query:
            raise ValueError("The inventory query must request public repositories")
        if cursor is None:
            state["reads"] = state.get("reads", 0) + 1
        repos = [repository("paper"), repository("ink")]
        if case == "empty":
            repos = []
        if case == "inventory visibility":
            repos[0]["isPrivate"] = True
        if case == "inventory owner":
            repos[0]["owner"]["login"] = "Example"
        if state["reads"] == 2:
            if case == "reordered":
                repos.reverse()
            if case == "changed":
                repos.pop()
            if case == "final visibility":
                repos[0]["isPrivate"] = True
            if case == "final owner":
                repos[0]["owner"]["login"] = "Example"
        result = page(repos, cursor)
        if case == "stalled":
            result["pageInfo"] = {"hasNextPage": True, "endCursor": "1"}
        return {"organization": {"repositories": result}}
    name = variables["name"]
    repo = repository(name)
    if case == "record visibility":
        repo["isPrivate"] = True
    if case == "record owner":
        repo["owner"]["login"] = "Example"
    if "pullRequests(" in query:
        connection = "pullRequests"
        first = issue(name)
        pull = dict(
            first,
            id=f"{name}-pull",
            number=7,
            mergedAt="2026-01-04T00:00:00Z",
            url=f"https://github.com/{ORG}/{name}/pull/7",
            body="Assisted-by: none",
            closingIssuesReferences={
                "nodes": [dict(first, repository=repository(name))],
                "pageInfo": {"hasNextPage": False},
            },
        )
        rows = [pull]
    else:
        connection = "issues"
        rows = [issue(name, 1), issue(name, 2)]
        if case == "render error":
            # A recent event with a non-GitHub address makes the renderer refuse publication.
            rows[0].update(
                createdAt="2026-01-06T00:00:00Z", url="https://example.invalid/event"
            )
    return {"repository": {**repo, connection: page(rows, cursor)}}


def main():
    if sys.argv[1:3] != ["api", "graphql"]:
        raise ValueError("Expected the public GraphQL collector")
    variables = dict(arg.split("=", 1) for arg in sys.argv[3:] if "=" in arg)
    state_file = Path(os.environ["PROFILE_FIXTURE_STATE"])
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    result = response(
        variables.pop("query"), variables, state, os.environ["PROFILE_FIXTURE_CASE"]
    )
    state_file.write_text(json.dumps(state))
    print(json.dumps({"data": result}))


if __name__ == "__main__":
    main()
