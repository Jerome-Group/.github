"""Enumerate collector inputs and check them against an independent acceptance table."""

import itertools

import collect
from public_fixture import ORG, repository, response
from support import control, mutant, require

SOURCES = ("profile/scripts/collect.py",)


def visibility(module):
    for owner, visible in itertools.product(
        [ORG, ORG.swapcase(), "Example"], [False, True]
    ):
        row = repository("paper", visible=visible, owner=owner)
        require(
            module.public_repository(row)
            == (visible and owner.casefold() == ORG.casefold()),
            f"visibility model disagrees for owner={owner}, public={visible}",
        )
    require(not module.public_repository(None), "missing repository accepted")


def replay(module, case, expected=None):
    state = {}
    try:
        repos, issues, pulls = module.collect(
            lambda query, **v: response(query, v, state, case)
        )
    except ValueError as error:
        require(
            expected is not None and expected in str(error),
            f"{case}: unexpected rejection {error}",
        )
        return
    require(expected is None, f"{case}: accepted incomplete or non-public collection")
    names = [] if case == "empty" else ["ink", "paper"]
    require(
        state.get("reads") == 2, f"{case}: inventory needs an independent final read"
    )
    require(
        sorted(r["nameWithOwner"] for r in repos)
        == [f"{ORG}/{name}" for name in names],
        f"{case}: public inventory differs",
    )
    require(
        sorted((r["repository"]["nameWithOwner"], r["number"]) for r in issues)
        == [(f"{ORG}/{name}", n) for name in names for n in (1, 2)],
        f"{case}: incomplete issue pages",
    )
    require(
        sorted(r["id"] for r in pulls) == [f"{name}-pull" for name in names],
        f"{case}: incomplete pull request pages",
    )


def verify(root):
    visibility(collect)
    cases = {
        "stable": None,
        "reordered": None,
        "empty": None,
        "changed": "Public inventory changed",
        "stalled": "Pagination did not advance",
        "inventory visibility": "Non-public or external",
        "inventory owner": "Non-public or external",
        "final visibility": "Non-public or external",
        "final owner": "Non-public or external",
        "record visibility": "visibility or ownership changed",
        "record owner": "visibility or ownership changed",
    }
    for case, reason in cases.items():
        replay(collect, case, reason)
    print(
        f"Model/runtime agreement: 7 visibility inputs, {len(cases)} paged inventory traces"
    )
    private = mutant(collect, 'and repository["isPrivate"] is False', "")
    control("ignore repository visibility", lambda: visibility(private), "public=False")
    changed = mutant(collect, "in repositories(api)} != {", "in selected} != {")
    control(
        "reuse initial inventory",
        lambda: replay(changed, "changed", cases["changed"]),
        "accepted incomplete",
    )
