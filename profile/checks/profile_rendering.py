"""Exercise the public renderer against independent schema and output properties."""

import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

import collect
import dashboard
from public_fixture import ORG, PAYLOADS, TITLE, aggregate, issue, repository, response
from support import control, mutant, require

SOURCES = tuple(
    f"profile/scripts/{name}.py"
    for name in ("assistance", "collect", "dashboard", "world")
)
SVG = "{http://www.w3.org/2000/svg}"


def rejected(module, data, label):
    try:
        module.validate_source_lines(data)
    except ValueError:
        return
    require(False, f"aggregate accepted {label}")


def aggregates(module):
    data = aggregate()
    require(module.validate_source_lines(data) == data, "valid aggregate changed")
    for key in data:
        rejected(module, {k: v for k, v in data.items() if k != key}, f"missing {key}")
    rejected(module, dict(data, detail="fixture marker"), "per-repository detail")
    rejected(module, dict(data, repository_count=True), "boolean count")
    for kind in ("files", "code", "comment", "blank"):
        counts = data["totals"]
        rejected(
            module,
            dict(data, totals=dict(counts, **{kind: counts[kind] + 1})),
            f"inconsistent {kind}",
        )
        rejected(
            module, dict(data, totals=dict(counts, **{kind: -1})), f"negative {kind}"
        )
    rows = copy.deepcopy(data)
    rows["by_language"]["Ink & Paper"]["path"] = "fixture marker"
    rejected(module, rows, "per-file detail")


def render(module, empty=False):
    state = {}
    repos, issues, pulls = collect.collect(
        lambda query, **v: response(query, v, state, "empty" if empty else "stable")
    )
    hidden = repository("filtered-fixture", visible=False)
    excluded = dict(
        issue("filtered-fixture"), title="EXCLUDED FIXTURE RECORD", repository=hidden
    )
    if pulls:
        pulls[0]["closingIssuesReferences"]["nodes"].append(excluded)
    # A second boundary test passes rejected input directly to the summarizer.
    repos.append(hidden)
    issues.append(excluded)
    with tempfile.TemporaryDirectory(prefix="profile-render-") as directory:
        path = Path(directory)
        source = module.validate_source_lines(aggregate())
        module.render_snapshot(
            path,
            (repos, issues, pulls),
            source,
            dt.datetime(2026, 1, 6, tzinfo=dt.timezone.utc),
        )
        files = {p.name: p.read_text() for p in path.iterdir()}
    require(files.keys() == PAYLOADS, "renderer payload inventory differs")
    require(
        all(
            "filtered-fixture" not in s and "EXCLUDED FIXTURE RECORD" not in s
            for s in files.values()
        ),
        "excluded record reached a public payload",
    )
    snapshot = json.loads(files["snapshot.json"])
    count = 0 if empty else 2
    require(
        snapshot["counts"] == [count] * 3
        and snapshot["assistance"]["Unassisted"] == count,
        "snapshot counts disagree with public fixture",
    )
    require(snapshot["source_lines"] == source, "snapshot altered aggregate")
    require(
        snapshot["repositories"] == ([] if empty else [f"{ORG}/ink", f"{ORG}/paper"]),
        "snapshot repository membership differs",
    )
    markdown = files["README.md"]
    require(
        f"| PRs merged | {count} |" in markdown
        and "| Ink & Paper | 7 | 2 | 0 | 1 |" in markdown,
        "Markdown activity or language totals differ",
    )
    if not empty:
        require(
            "Paper &amp; Ink &#91;v2&#93;" in markdown,
            "Markdown title escaping is incomplete",
        )
    parsed = {}
    for name in sorted(PAYLOADS):
        if name.endswith(".svg"):
            try:
                parsed[name] = ET.fromstring(files[name])
            except ET.ParseError as error:
                raise ValueError(
                    f"{name}: expected well-formed SVG: {error}"
                ) from error
            require(parsed[name].tag == SVG + "svg", f"non-SVG root in {name}")
    for name, width in (("world.svg", "900"), ("world-mobile.svg", "480")):
        graphic = parsed[name]
        text = " ".join(graphic.itertext())
        require(
            graphic.get("width") == width and "Ink & Paper" in text,
            f"{name}: world edition or language changed",
        )
        if empty:
            require(
                "No public events recorded." in text, f"{name}: missing empty state"
            )
        else:
            links = {a.get("href") for a in graphic.iter(SVG + "a")}
            require(
                TITLE in text and links == {e["url"] for e in snapshot["recent"]},
                f"{name}: recent event text/links differ from snapshot",
            )


def verify(root):
    aggregates(dashboard)
    render(dashboard)
    render(dashboard, empty=True)
    print(
        "Model/runtime agreement: 17 aggregate inputs; empty and populated filtered snapshots; 9 payloads per render"
    )
    loosened = mutant(
        dashboard,
        '!= {"schema", "updated", "repository_count", "by_language", "totals"}',
        '< {"schema", "updated", "repository_count", "by_language", "totals"}',
    )
    control(
        "allow extra aggregate fields",
        lambda: rejected(
            loosened,
            dict(aggregate(), detail="fixture marker"),
            "per-repository detail",
        ),
        "accepted per-repository detail",
    )
    unescaped = mutant(dashboard, 'html.escape(item["title"])', 'item["title"]')
    control(
        "omit Markdown title escaping",
        lambda: render(unescaped),
        "Markdown title escaping",
    )
