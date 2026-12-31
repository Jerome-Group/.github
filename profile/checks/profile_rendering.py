"""Model browser mode selection, row coverage and recovery from stale anchors."""

import json
import re
from html.parser import HTMLParser
from itertools import product
from pathlib import Path

import layout
from records import PROJECTS, SOCIALS

PROFILE = json.loads(
    (Path(__file__).resolve().parents[1] / "verification/schema.json").read_text()
)["entry"]
CHART = ".agents/skills/profile-rendering/chart.mmd"
SOURCES = (
    "profile/records.py",
    "profile/layout.py",
    "profile/links.json",
    "profile/release.py",
    "profile/verification/schema.json",
    CHART,
)


class Anchors(HTMLParser):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.stack = []
        self.sources = []
        self.rows = []
        self.row = []
        self.blocks = 0
        self.phone = []
        self.href = None
        self.linked_image = False

    def finish_row(self):
        if sum(width for _, width, _, _ in self.row) != 100:
            raise ValueError("Unfilled row")
        self.rows.append(self.row)
        self.row = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if (
            tag in ("details", "summary")
            or {"hidden", "style", "aria-hidden"} & a.keys()
        ):
            raise ValueError("Rows must be directly visible")
        if (
            tag == "p"
            and not self.stack
            and not self.blocks
            and a == {"align": "center"}
        ):
            self.blocks += 1
        elif tag == "a" and self.stack == ["p"]:
            self.href = a["href"]
            self.linked_image = False
        elif tag == "picture" and self.stack in (["p"], ["p", "a"]):
            pass
        elif tag == "source" and self.stack[-1:] == ["picture"]:
            self.sources.append((a["media"], a["srcset"], a.get("width")))
            return
        elif tag == "img" and self.stack and self.stack[0] == "p":
            self.image(a)
            return
        elif tag == "br" and self.stack == ["p"]:
            self.finish_row()
            return
        else:
            raise ValueError("Unexpected profile markup")
        self.stack.append(tag)

    def image(self, attrs):
        src = attrs["src"]
        fallback = "night" if self.mode == "night" else "day"
        suffix = f"-{fallback}.svg"
        if not src.startswith(layout.RAW) or not src.endswith(suffix):
            raise ValueError("Broken image path")
        name = src.removeprefix(layout.RAW).removesuffix(suffix)
        alt = attrs["alt"]
        cell = name.startswith("table-")
        spacer = name.startswith("table-gap-")
        if (bool(alt.strip()) == spacer) or attrs["align"] != "top":
            raise ValueError("Missing link or caption")
        static = name in ("ocean", "table-head") or spacer
        if static:
            if self.stack != ["p", "picture"]:
                raise ValueError("Contribution heading must be static")
        elif not self.href or self.linked_image:
            raise ValueError("Missing link or caption")
        elif self.stack != (
            ["p", "a", "picture"] if self.mode == "auto" or cell else ["p", "a"]
        ):
            raise ValueError("Incorrect theme")
        expected_sources = []
        dark = "(prefers-color-scheme: dark)"
        if cell:
            query = "(max-width: 520px)"
            width = "0%" if static else self.sources[0][2] if self.sources else None
            if not static and width not in {"25%", "50%", "75%", "100%"}:
                raise ValueError("Incorrect phone width")
            phone = src if static else src.removesuffix(suffix) + "-phone" + suffix
            if not static and self.mode == "auto":
                expected_sources.append(
                    (
                        dark + " and " + query,
                        phone.removesuffix("day.svg") + "night.svg",
                        width,
                    )
                )
            expected_sources.append((query, phone, width))
            if not static:
                self.phone.append((self.href, int(width[:-1])))
        if self.mode == "auto":
            expected_sources.append(
                (dark, src.removesuffix("day.svg") + "night.svg", None)
            )
            if not cell:
                expected_sources.append(("(prefers-color-scheme: light)", src, None))
        if self.sources != expected_sources:
            raise ValueError("Incorrect theme")
        self.sources = []
        self.linked_image = True
        if sum(width for _, width, _, _ in self.row) == 100:
            self.finish_row()
        self.row.append((name, int(attrs["width"].removesuffix("%")), self.href, alt))

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise ValueError("Unexpected profile markup")
        if tag == "a":
            if not self.linked_image:
                raise ValueError("Image and link counts differ")
            self.href = None
        if tag == "p":
            self.finish_row()

    def handle_data(self, data):
        if data.strip():
            raise ValueError("Unexpected profile text")


def inspect(page, mode, groups):
    observed = Anchors(mode)
    observed.feed(page)
    observed.close()
    if observed.stack or observed.sources or observed.blocks != 1:
        raise ValueError("Incomplete page")
    geometry = [[(name, width) for name, width, _, _ in row] for row in observed.rows]
    if geometry[:6] != [
        [
            (f"nav-{i}" + ("-selected" if i == layout.MODES.index(mode) else ""), 25)
            for i in range(4)
        ],
        [("atrium", 100)],
        [("academic-os", 50), ("formalith", 50)],
        [("ntulearn", 50), ("alperin", 50)],
        [("clock", 50), ("languages", 50)],
        [("ocean", 100)],
    ]:
        raise ValueError("Missing overview columns")
    if observed.rows[5][0][3] != (
        f"Open-source contributions · {sum(len(g['prs']) for g in groups):,} merged."
    ):
        raise ValueError("Incorrect contribution total")
    expected = []
    phone = []
    if groups:
        expected.append(
            [("table-head", 100, None, "Repository · Stars · Merged · Pull requests")]
        )
    widths = {1: (41,), 2: (13, 28), 3: (13, 13, 15)}
    for g in groups:
        repo, numbers = g["repo"], g["prs"]
        slug = layout.shelf(repo)
        url = "https://github.com/" + repo
        phone.append((url, 100))
        for i in range(0, len(numbers), 4):
            part = numbers[i : i + 4]
            spans = {1: (100,), 2: (25, 75), 3: (25, 25, 50), 4: (25, 25, 25, 25)}[
                len(part)
            ]
            phone.extend(
                (f"{url}/pull/{n}", width) for n, width in zip(part, spans, strict=True)
            )
        for i in range(0, len(numbers), 3):
            part = numbers[i : i + 3]
            if i:
                label = (
                    f"table-gap-{slug.removeprefix('table-')}-{i // 3}",
                    59,
                    None,
                    "",
                )
            else:
                label = (
                    slug,
                    59,
                    url,
                    f"{repo} · Stars and merged PRs. View repository.",
                )
            expected.append(
                [
                    label,
                    *[
                        (
                            f"{slug}-{n}",
                            width,
                            f"{url}/pull/{n}",
                            f"{repo} #{n}" + ("," if n != numbers[-1] else ""),
                        )
                        for n, width in zip(part, widths[len(part)], strict=True)
                    ],
                ]
            )
    actual = observed.rows[6:-1]
    if [[item[2] for item in row] for row in actual] != [
        [item[2] for item in row] for row in expected
    ]:
        raise ValueError("Stale anchor")
    if observed.phone != phone:
        raise ValueError("Incorrect phone rows")
    if actual != expected:
        raise ValueError("Incorrect contribution tiles")
    if observed.rows[-1] != [
        *[
            (f"social-{i}", 11, url, alt)
            for i, (alt, url) in enumerate(SOCIALS.items())
        ],
        *[
            (f"policy-{i}", width, layout.REPO + "/blob/main/" + name, label)
            for i, (name, width, label) in enumerate(
                zip(
                    layout.POLICIES,
                    (19, 22, 15),
                    ("Contributing", "Code of conduct", "Security"),
                    strict=True,
                )
            )
        ],
    ]:
        raise ValueError("Incorrect footer tiles")
    hrefs = [href for row in observed.rows for _, _, href, _ in row]
    for target in ["https://github.com/" + k for k in PROJECTS]:
        if hrefs.count(target) != 1:
            raise ValueError("Missing project link")
    return observed


def verify(root):
    entry = (root / PROFILE).read_bytes().decode("utf-8")
    inspect(entry, "auto", layout.page_groups(entry))
    chart = set(
        re.findall(
            r"^    (\w+) --> (\w+) : ([a-z]+)$",
            (root / CHART).read_text(),
            re.MULTILINE,
        )
    )
    trace = {("Published", "Readable", "readback")}
    additional_cases = list(product(layout.MODES, (0, 5, 6, 8)))
    for mode, count in additional_cases:
        groups = (
            [{"repo": "upstream/item", "prs": list(range(1, count + 1))}]
            if count
            else []
        )
        inspect(layout.page(groups, mode), mode, groups)
    mutation_cases = list(product(layout.MODES, (1, 2, 3, 4, 7, 9, 20)))
    for mode, count in mutation_cases:
        groups = [{"repo": "upstream/item", "prs": list(range(1, count + 1))}]
        page = layout.page(groups, mode)
        trace.add(("Snapshot", "Assembled", "generate"))
        result = inspect(page, mode, groups)
        if mode == "auto" and layout.page_groups(page) != groups:
            raise ValueError("Generated links failed round trip")
        trace.add(("Assembled", "Readable", "validate"))
        if len(result.rows) != 8 + (count + 2) // 3:
            raise ValueError("Unexpected row count")
        for fault, value in [
            (
                "Incorrect phone width",
                page.replace('width="100%"><source', 'width="9%"><source', 1)
                if mode == "auto"
                else page.replace('width="100%"><img', 'width="9%"><img', 1),
            ),
            ("Stale anchor", page.replace('/pull/1"', '/pull/0"', 1)),
            ("Unfilled row", page.replace('width="25%"', 'width="20%"', 1)),
            (
                "Rows must be directly visible",
                page.replace('<p align="center">', '<details><p align="center">', 1),
            ),
            (
                "Contribution heading must be static",
                page.replace(
                    "\n<picture>", '\n<a href="https://github.com/"><picture>', 1
                ),
            ),
            (
                "Missing overview columns",
                page.replace('width="50%"', 'width="49%"', 1).replace(
                    'width="50%"', 'width="51%"', 1
                ),
            ),
            (
                "Missing link or caption",
                page.replace('alt="Automatic theme"', 'alt=""', 1),
            ),
        ]:
            try:
                inspect(value, mode, groups)
            except ValueError as exc:
                if str(exc) != fault:
                    raise
                trace.add(("Assembled", "Rejected", "reject"))
            else:
                raise ValueError("Negative control survived: " + fault)
            inspect(layout.page(groups, mode), mode, groups)
            trace.add(("Rejected", "Assembled", "regenerate"))
    new_links = [
        {"repo": "added/feature", "prs": [6]},
        {"repo": "upstream/item", "prs": [7]},
    ]
    changed = layout.page(new_links)
    if layout.page_groups(changed) != new_links:
        raise ValueError("Changed links failed round trip")
    try:
        layout.page_groups(changed.replace('/pull/6"', '/pull/16"', 1))
    except ValueError as exc:
        if str(exc) != "Unexpected content in generated profile README":
            raise
    else:
        raise ValueError("Mismatched caption and anchor survived round trip")
    if chart != trace or len(trace) != 5:
        raise ValueError("Statechart does not match replay")
    print(
        json.dumps(
            {
                "pages": len(mutation_cases) + len(additional_cases),
                "mutations": len(mutation_cases) * 7 + 1,
                "transitions": sorted(trace),
                "unreplayed": [],
            }
        )
    )
