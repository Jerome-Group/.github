"""Model browser mode selection, row coverage and recovery from stale anchors."""

from html.parser import HTMLParser
from itertools import product
from pathlib import Path
import json
import re
import layout
from records import SOCIALS, PROJECTS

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
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.captions = []
        self.sources = []
        self.width = 0
        self.inside = False
        self.rows = 1

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            if self.inside:
                raise ValueError("Nested link")
            self.inside = True
            self.hrefs.append(a["href"])
        if tag == "source":
            self.sources.append((a["media"], a["srcset"]))
        if tag == "img":
            if not self.inside or not a["alt"].strip() or a["align"] != "top":
                raise ValueError("Missing link or caption")
            self.width += int(a["width"].removesuffix("%"))
            self.captions.append(a["src"])
        if tag == "br":
            if self.width != 100:
                raise ValueError("Unfilled row")
            self.rows += 1
            self.width = 0

    def handle_endtag(self, tag):
        if tag == "a":
            if len(self.hrefs) != len(self.captions):
                raise ValueError("Image and link counts differ")
            self.inside = False


def inspect(page, mode, groups):
    observed = Anchors()
    observed.feed(page)
    if observed.inside or observed.width != 100:
        raise ValueError("Incomplete page")
    for target in [*SOCIALS.values(), *["https://github.com/" + k for k in PROJECTS]]:
        if observed.hrefs.count(target) != 1:
            raise ValueError("Missing project or social link")
    provided = [h for h in observed.hrefs if "/pull/" in h]
    expected = [
        f"https://github.com/{g['repo']}/pull/{n}" for g in groups for n in g["prs"]
    ]
    if expected != provided:
        raise ValueError("Stale anchor")
    fallback = "night" if mode == "night" else "day"
    if not all(
        name.startswith(layout.RAW) and name.endswith("-" + fallback + ".svg")
        for name in observed.captions
    ):
        raise ValueError("Broken image path")
    sources = []
    if mode == "auto":
        for path in observed.captions:
            sources.extend(
                [
                    (
                        "(prefers-color-scheme: dark)",
                        path.removesuffix("day.svg") + "night.svg",
                    ),
                    ("(prefers-color-scheme: light)", path),
                ]
            )
    if observed.sources != sources:
        raise ValueError("Incorrect theme")
    return observed


def verify(root):
    entry = (root / PROFILE).read_bytes().decode("utf-8")
    inspect(entry, "auto", layout.page_groups(entry))
    chart = set(
        re.findall(
            r"^    (\w+) --> (\w+) : ([a-z]+)$", (root / CHART).read_text(), re.M
        )
    )
    trace = {("Published", "Readable", "readback")}
    tests = 0
    for mode, count in product(layout.MODES, range(1, 8)):
        groups = [dict(repo="upstream/item", prs=list(range(1, count + 1)))]
        page = layout.page(groups, mode)
        trace.add(("Snapshot", "Assembled", "generate"))
        result = inspect(page, mode, groups)
        if mode == "auto" and layout.page_groups(page) != groups:
            raise ValueError("Generated links failed round trip")
        trace.add(("Assembled", "Readable", "validate"))
        if result.rows != 12 + (count + 2) // 3:
            raise ValueError("Unexpected row count")
        for fault, value in [
            ("Stale anchor", page.replace('/pull/1"', '/pull/0"', 1)),
            ("Unfilled row", page.replace('width="25%"', 'width="20%"', 1)),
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
        tests += 1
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
            dict(
                pages=tests,
                mutations=tests * 3 + 1,
                transitions=sorted(trace),
                unreplayed=[],
            )
        )
    )
