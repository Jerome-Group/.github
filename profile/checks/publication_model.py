"""Bounded public refresh model. Each step carries its observable event."""

import re

from support import require

CASES = (
    "invalid",
    "changed",
    "render error",
    "missing",
    "push refused",
    "publish",
    "identical",
)
STARTS = ("[*]", "Published", "Unchanged", "Failed")


def path(start, case):
    require(start in STARTS and case in CASES, "unknown refresh model input")
    initial = {"[*]": "dispatch", "Failed": "retry"}.get(start, "next refresh")
    steps = [(start, "Validating", initial)]
    for source, target, event, failure, reason in (
        (
            "Validating",
            "Collecting",
            "aggregate accepted",
            "invalid",
            "invalid aggregate",
        ),
        (
            "Collecting",
            "Rendering",
            "collection complete",
            "changed",
            "inventory changed",
        ),
        (
            "Rendering",
            "Checking",
            "nine files rendered",
            "render error",
            "render rejected",
        ),
        ("Checking", "Staged", "files staged", "missing", "missing payload"),
    ):
        if case == failure:
            return steps + [(source, "Failed", reason)]
        steps.append((source, target, event))
    outcome = {
        "publish": ("Published", "remote advanced"),
        "identical": ("Unchanged", "identical tree"),
        "push refused": ("Failed", "push refused"),
    }
    return steps + [("Staged", *outcome[case])]


def graph():
    return {edge for start in STARTS for case in CASES for edge in path(start, case)}


def compare_chart(chart, expected):
    rows = chart.strip().splitlines()
    require(rows and rows[0].strip() == "stateDiagram-v2", "missing state diagram")
    edges = []
    for line in rows[1:]:
        match = re.fullmatch(r"\s*(\w+|\[\*\]) --> (\w+): ([a-z ]+)", line)
        require(match, f"unrecognized chart row: {line}")
        edges.append(match.groups())
    require(len(edges) == len(set(edges)), "duplicate chart edge")
    require(
        set(edges) == expected,
        f"chart/model edges differ: {sorted(set(edges) ^ expected)}",
    )
