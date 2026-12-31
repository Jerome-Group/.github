"""Generate GitHub-native links for one continuous image in three viewing modes."""

import hashlib
import json
import re
from html import escape
from pathlib import Path
from typing import NamedTuple

from records import (
    OWNERS,
    PROJECTS,
    SOCIALS,
    count,
    exact,
    order,
    owner,
    timestamp,
    validate,
    window,
)

REPO = "https://github.com/Jerome-Group/.github"
PUBLISHED = REPO + "/blob/profile-data/"
TEXT = REPO + "/tree/profile-data"
RAW = "https://raw.githubusercontent.com/Jerome-Group/.github/profile-data/art/"
POLICIES = ("CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md")
MODES = ("auto", "day", "night")
THEMES = ("day", "night")
SELECTION = Path(__file__).with_name("links.json")


class Link(NamedTuple):
    name: str
    url: str | None
    alt: str
    width: int = 100
    full_plate: bool = False
    phone: int | None = None


def check_groups(groups):
    if type(groups) is not list:
        raise ValueError("Expected grouped links")
    found = set()
    for g in groups:
        exact(g, "repo prs")
        repo = g["repo"]
        if owner(repo) in {x.lower() for x in OWNERS} or repo.casefold() in found:
            raise ValueError(
                "Only public links outside the two owners belong in this list"
            )
        found.add(repo.casefold())
        numbers = g["prs"]
        if (
            not isinstance(numbers, list)
            or not numbers
            or any(count(n) < 1 for n in numbers)
            or numbers != sorted(set(numbers))
        ):
            raise ValueError("Use unique ascending pull request numbers")
    return groups


def selection():
    return check_groups(json.loads(SELECTION.read_bytes()))


def current(data):
    return check_groups(
        [{"repo": g["repo"], "prs": g["prs"]} for g in validate(data)["upstream"]]
    )


def fixture():
    stamp = "2026-12-31T17:00:00Z"
    months = window(timestamp(stamp))
    months["2026-12"] = 8
    return validate(
        {
            "version": 2,
            "as_of": stamp,
            "merged": 12,
            "months": months,
            "repositories": 5,
            "projects": {k: {"stars": 1, "merged": 1} for k in PROJECTS},
            "languages": {"Python": 7, "Lean": 4},
            "code_lines": 11,
            "upstream": [dict(g, stars=2) for g in selection()],
        }
    )


def shelf(repo):
    return "table-" + hashlib.sha256(repo.casefold().encode()).hexdigest()[:16]


def table(groups):
    if groups:
        yield [
            Link(
                "table-head",
                None,
                "Repository · Stars · Merged · Pull requests",
                phone=0,
            )
        ]
    for group in groups:
        repo = group["repo"]
        numbers = group["prs"]
        key = shelf(repo)
        url = "https://github.com/" + repo
        lines = (len(numbers) + 2) // 3
        for line in range(lines):
            if line == 0:
                label = Link(
                    key,
                    url,
                    f"{repo} · Stars and merged PRs. View repository.",
                    59,
                    phone=100,
                )
            else:
                label = Link(
                    f"table-gap-{key.removeprefix('table-')}-{line}",
                    None,
                    "",
                    59,
                    phone=0,
                )
            batch = numbers[3 * line : 3 * line + 3]
            yield [
                label,
                *(
                    Link(
                        f"{key}-{n}",
                        f"{url}/pull/{n}",
                        f"{repo} #{n}" + ("," if n != numbers[-1] else ""),
                        13 if i + 1 < len(batch) else 41 - i * 13,
                        phone=25
                        if n != numbers[-1]
                        else 100 - 25 * ((len(numbers) - 1) % 4),
                    )
                    for i, n in enumerate(batch)
                ),
            ]


def rows(groups, mode):
    check_groups(groups)
    active = MODES.index(mode)
    nav = [
        Link(f"nav-{i}" + ("-selected" if i == active else ""), url, text, 25)
        for i, (url, text) in enumerate(
            zip(
                [*(PUBLISHED + m + ".md" for m in MODES), TEXT],
                ["Automatic theme", "Light edition", "Dark edition", "Text and data"],
            )
        )
    ]
    yield nav
    yield [
        Link(
            "atrium",
            TEXT,
            "Jerome Queck · Jerome Group. Mathematics & software. Updated in UTC and SGT. Open the dated record.",
        )
    ]
    projects = []
    for slug, (repo, (name, why)) in zip(
        ("academic-os", "formalith", "ntulearn", "alperin"),
        PROJECTS.items(),
        strict=True,
    ):
        projects.append(
            Link(
                slug,
                "https://github.com/" + repo,
                f"{name}. {why} View project, merged PRs and stars.",
                50,
                full_plate=True,
            )
        )
    yield projects[:2]
    yield projects[2:]
    yield [
        Link(
            "clock",
            TEXT + "#pull-requests",
            "All merged pull requests across both owners, public and private, excluding forks. Six-month UTC merge clock including this month. Open exact counts.",
            50,
            full_plate=True,
        ),
        Link(
            "languages",
            TEXT + "#languages",
            "Code lines by language across the same repositories. Open the complete table.",
            50,
            full_plate=True,
        ),
    ]
    yield [
        Link(
            "ocean",
            None,
            f"Open-source contributions · {sum(len(group['prs']) for group in groups):,} merged.",
        )
    ]
    yield from table(groups)
    yield [
        *(
            Link(f"social-{i}", value, key, 11)
            for i, (key, value) in enumerate(SOCIALS.items())
        ),
        *(
            Link(f"policy-{i}", REPO + "/blob/main/" + name, label, w)
            for i, (name, label, w) in enumerate(
                zip(
                    POLICIES,
                    ("Contributing", "Code of conduct", "Security"),
                    (19, 22, 15),
                    strict=True,
                )
            )
        ),
    ]


def tile(link, mode):
    def url(theme, narrow=False):
        name = link.name + ("-phone" if narrow and link.phone else "")
        return f"{RAW}{name}-{theme}.svg"

    def source(media, theme, narrow=False):
        width = f' width="{link.phone}%"' if narrow else ""
        return f'<source media="{media}" srcset="{url(theme, narrow)}"{width}>'

    fallback = "night" if mode == "night" else "day"
    dark = "(prefers-color-scheme: dark)"
    small = "(max-width: 520px)"
    sources = ""
    if link.phone is not None:
        if mode == "auto" and link.phone:
            sources += source(f"{dark} and {small}", "night", True)
        sources += source(small, fallback, True)
    if mode == "auto":
        sources += source(dark, "night")
        if link.phone is None:
            sources += source("(prefers-color-scheme: light)", "day")
    img = f'<img align="top" width="{link.width}%" alt="{escape(link.alt)}" src="{url(fallback)}">'
    if sources or link.url is None:
        img = f"<picture>{sources}{img}</picture>"
    if link.url is None:
        return img
    return f'<a href="{escape(link.url)}">{img}</a>'


def page(groups, mode="auto"):
    parts = []
    previous = None
    for row in rows(groups, mode):
        if sum(link.width for link in row) != 100:
            raise ValueError("Each row must fill the profile")
        if row[0].name.startswith("table-gap-") or previous == "table-head":
            parts[-1].extend(row)
        else:
            parts.append(row)
        previous = row[0].name
    parts = ["".join(tile(link, mode) for link in run) for run in parts]
    return '<p align="center">\n' + "<br>\n".join(parts) + "\n</p>\n"


def page_groups(text):
    groups = {}
    for repo, number in re.findall(
        r'<a href="https://github\.com/([^/"<>]+/[^/"<>]+)/pull/([1-9][0-9]{0,11})">',
        text,
    ):
        groups.setdefault(repo, []).append(int(number))
    result = [{"repo": repo, "prs": numbers} for repo, numbers in groups.items()]
    if result != sorted(result, key=order):
        raise ValueError("Unexpected order in generated profile README")
    if text != page(result):
        raise ValueError("Unexpected content in generated profile README")
    return result


def articles(data):
    links = current(data)
    return {f"{mode}.md": page(links, mode) for mode in MODES}


def assets(data):
    groups = current(data)
    return {
        f"{link.name}{variant}-{theme}.svg": link.phone
        if variant
        else (100 if link.full_plate else link.width)
        for mode in MODES
        for row in rows(groups, mode)
        for link in row
        for variant in (("", "-phone") if link.phone else ("",))
        for theme in THEMES
    }
