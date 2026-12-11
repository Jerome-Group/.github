"""Render a public organisation activity snapshot; no private or personal totals."""

import datetime as dt
import html
import json
import os
import re
import sys
import textwrap
from collections import Counter
from pathlib import Path

from assistance import summarize_assistance
from collect import collect, public_repository
from world import render_world


def summarize(repositories, issues, pulls, today):
    names = {r["nameWithOwner"] for r in repositories if public_repository(r)}
    issues = {
        i["id"]: i
        for i in issues
        if public_repository(i["repository"])
        and i["repository"]["nameWithOwner"] in names
    }
    pulls = {
        p["id"]: p
        for p in pulls
        if public_repository(p["repository"])
        and p["repository"]["nameWithOwner"] in names
    }
    resolved = {}
    events = []

    def event(item, action, timestamp):
        events.append(
            dict(
                date=timestamp,
                action=action,
                title=item["title"],
                url=item["url"],
                repository=item["repository"]["nameWithOwner"],
                number=item["number"],
            )
        )

    for issue in issues.values():
        event(issue, "Issue opened", issue["createdAt"])
    merged = 0
    for pull in pulls.values():
        event(pull, "PR opened", pull["createdAt"])
        if not pull["mergedAt"]:
            continue
        merged += 1
        event(pull, "PR merged", pull["mergedAt"])
        references = pull["closingIssuesReferences"]
        if references["pageInfo"]["hasNextPage"]:
            raise ValueError("Closing issue references truncated; retaining snapshot")
        for issue in references["nodes"]:
            if (
                public_repository(issue["repository"])
                and issue["repository"]["nameWithOwner"] in names
                and issue["id"] in issues
                and issue["closed"]
                and issue["closedAt"]
                and issue["closedAt"] >= pull["mergedAt"]
            ):
                resolved[issue["id"]] = issue
    for issue in resolved.values():
        event(issue, "Linked issue resolved", issue["closedAt"])
    start = today - dt.timedelta(days=364)
    window = [e for e in events if str(start) <= e["date"][:10] <= str(today)]
    days = Counter(e["date"][:10] for e in window)
    months = {}
    for days_after in range((today - start).days + 1):
        month = (start + dt.timedelta(days=days_after)).strftime("%Y-%m")
        months.setdefault(month, 0)
    for e in window:
        if e["action"] == "PR merged":
            months[e["date"][:7]] += 1
    kinds = dict(sorted(Counter(e["action"] for e in window).items()))
    return {
        "repositories": sorted(names),
        "counts": [len(pulls), merged, len(resolved)],
        "assistance": summarize_assistance(pulls.values()),
        "start": str(start),
        "end": str(today),
        "days": dict(sorted(days.items())),
        "merge_months": months,
        "event_kinds": kinds,
        "recent": sorted(events, key=lambda e: (e["date"], e["url"]), reverse=True)[:2],
    }


def panel(title, body, height, width=820):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
<title>{html.escape(title)}</title>
<rect width="{width}" height="{height}" fill="#231a2d"/>
<path d="M5 {height}V5H{width - 5}V{height}" fill="none" stroke="#805750" stroke-width="5"/>
<path d="M8 8H{width - 8}" stroke="#b98360" stroke-width="2"/>
<g font-family="Segoe UI,Arial,sans-serif">{body}</g></svg>'''


def text(x, y, value, size=14, color="#f6e3b7", max_width=None):
    fit = (
        f' textLength="{min(max_width, len(str(value)) * size * 0.6):.1f}" lengthAdjust="spacingAndGlyphs"'
        if max_width is not None
        else ""
    )
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{fit}>{html.escape(str(value))}</text>'


def counters(snapshot, updated):
    labels = ["PRs opened", "PRs merged", "Linked issues resolved"]
    colors = ["#efb87b", "#efb48b", "#e8e2d3"]
    body = text(32, 39, "PUBLIC WORK / ALL TIME", 23, "#efb87b")
    for index, (count, label, color) in enumerate(
        zip(snapshot["counts"], labels, colors)
    ):
        y = 92 + index * 66
        body += f'<path d="M32 {y + 18}H608" stroke="#795249"/>'
        body += text(32, y, f"0{index + 1}", 21, color)
        body += text(85, y, label, 27)
        body += f'<text x="608" y="{y}" text-anchor="end" font-size="38" fill="{color}">{count:,}</text>'
    body += text(32, 287, f"Updated {updated}", 21, "#ddc3aa")
    return panel("Public organisation PR and linked issue totals", body, 310, width=640)


def calendar(snapshot):
    start = dt.date.fromisoformat(snapshot["start"])
    end = dt.date.fromisoformat(snapshot["end"])
    sunday = start - dt.timedelta(days=(start.weekday() + 1) % 7)
    palette = ["#202c40", "#255e63", "#268e88", "#2cc5ae", "#8af0cc"]
    days = snapshot["days"]
    maximum = max(days.values(), default=1) or 1
    body = text(28, 32, "A year of public activity", 20)
    body += text(625, 32, f"{sum(days.values()):,} events", 13)
    date = start
    months = set()
    while date <= end:
        offset = (date - sunday).days
        x = 28 + offset // 7 * 14
        count = days.get(str(date), 0)
        level = min(4, max(1, round(count / maximum * 4))) if count else 0
        if date.day == 1 and date.strftime("%Y-%m") not in months and x < 755:
            body += text(x, 54, date.strftime("%b"), 10, "#d3b9a8")
            months.add(date.strftime("%Y-%m"))
        body += f'<rect x="{x}" y="{65 + offset % 7 * 14}" width="11" height="11" rx="2" fill="{palette[level]}"><title>{date}: {count} events</title></rect>'
        date += dt.timedelta(days=1)
    body += text(
        28,
        187,
        f"{start} → {end} · Issue/PR openings, PR merges and linked resolutions · UTC",
        12,
        "#d3b9a8",
    )
    return panel("365 days of public organisation issue and PR activity", body, 207)


def activity(snapshot):
    body = '<g font-family="ui-monospace,monospace">' + text(
        28, 36, "Recent public work", 25, "#efb87b"
    )
    for index, item in enumerate(snapshot["recent"]):
        y = 80 + index * 132
        for line, value in enumerate(
            textwrap.wrap(item["title"], width=40, max_lines=2, placeholder="…")
        ):
            body += text(28, y + line * 28, value, 24, max_width=576)
        repository = f"{item['repository']}#{item['number']}"
        repository = repository if len(repository) <= 48 else repository[:45] + "…"
        body += text(28, y + 62, repository, 20, "#ddc3aa", max_width=576)
        body += text(
            28, y + 88, f"{item['action']} · {item['date'][:10]}", 20, "#ddc3aa"
        )
    if not snapshot["recent"]:
        body += text(28, 80, "No public issue or PR activity yet.", 24)
    return panel(
        "Two recent public organisation events. Full titles and links in the snapshot README.",
        body + "</g>",
        68 + max(1, len(snapshot["recent"])) * 132,
        width=640,
    )


def assistance(snapshot):
    body = text(28, 36, "Claude & Codex assistance", 20)
    body += text(
        28, 62, "Merged public PRs · declared model families · all time", 12, "#d3b9a8"
    )
    total = sum(snapshot["assistance"].values())
    colors = ["#e6a77c", "#2dd4bf", "#a78bfa", "#fbbf24", "#d3b9a8", "#64748b"]
    for index, ((label, count), color) in enumerate(
        zip(snapshot["assistance"].items(), colors)
    ):
        y = 96 + index * 35
        width = 420 * count / total if total else 0
        share = f"{100 * count / total:.1f}%" if total else "0.0%"
        body += text(28, y, label, 14)
        body += f'<rect x="192" y="{y - 14}" width="420" height="18" rx="4" fill="#3b2939"/>'
        body += f'<rect x="192" y="{y - 14}" width="{width:.1f}" height="18" rx="4" fill="{color}"/>'
        body += text(630, y, f"{count:,} PRs · {share}", 14)
    body += text(
        28,
        310,
        "One category per PR. Attribution is not lines of code, effort or app usage.",
        12,
        "#d3b9a8",
    )
    return panel("Merged PRs by declared Claude and Codex/OpenAI assistance", body, 331)


def languages(source):
    width = 640
    rows = sorted(
        (
            (name, counts["code"])
            for name, counts in source["by_language"].items()
            if counts["code"]
        ),
        key=lambda item: (-item[1], item[0]),
    )
    peak = rows[0][1] if rows else 1
    total = source["totals"]
    body = (
        '<text x="27" y="43" font-size="32" font-family="Georgia,serif" '
        'fill="#f6e3b7">Languages / code lines</text>'
    )
    body += text(
        27,
        74,
        f"{source['repository_count']} org repositories · all authors · cloc 2.10",
        19,
        "#ddc3aa",
    )
    for index, (name, count) in enumerate(rows[:10]):
        y = 117 + index * 43
        body += text(27, y, name, 22, max_width=440)
        body += (
            f'<text x="{width - 27}" y="{y}" font-size="22" text-anchor="end" '
            f'font-family="ui-monospace,monospace" fill="#f6e3b7">{count:,}</text>'
        )
        bar = max(2, (width - 54) * count / peak)
        body += (
            f'<rect x="27" y="{y + 9}" width="{bar:.2f}" height="5" fill="#edb071"/>'
        )
    y = 117 + len(rows[:10]) * 43
    if not rows:
        body += text(27, y, "No classified code lines", 20)
        y += 30
    if len(rows) > 10:
        other = sum(count for _, count in rows[10:])
        body += text(27, y, f"Other languages · {other:,} code lines", 20, "#ddc3aa")
        y += 32
    body += text(
        27,
        y + 2,
        f"{total['code']:,} code lines · {total['files']:,} classified files",
        20,
    )
    body += text(
        27,
        y + 29,
        f"{total['comment']:,} comment · {total['blank']:,} blank lines",
        18,
        "#ddc3aa",
    )
    body += text(
        27, y + 55, "Default branches · public and private repos", 18, "#ddc3aa"
    )
    return panel(
        "Languages and code lines across all organisation repositories",
        body,
        y + 80,
        width,
    )


def validate_source_lines(source):
    counts = ("files", "code", "comment", "blank")

    def valid_row(row):
        return (
            isinstance(row, dict)
            and row.keys() == set(counts)
            and all(type(row[key]) is int and 0 <= row[key] < 10**12 for key in counts)
        )

    if (
        not isinstance(source, dict)
        or source.keys()
        != {"schema", "updated", "repository_count", "by_language", "totals"}
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or type(source["repository_count"]) is not int
        or not 1 <= source["repository_count"] <= 10000
        or not isinstance(source["updated"], str)
        or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", source["updated"]
        )
        or not valid_row(source["totals"])
        or not isinstance(source["by_language"], dict)
    ):
        raise ValueError("Expected organisation source-count aggregate")
    dt.datetime.fromisoformat(source["updated"])
    for name, row in source["by_language"].items():
        if not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9 .+#/&'()_-]{0,70}", name
        ) or not valid_row(row):
            raise ValueError("Invalid language total")
    for key in counts:
        if source["totals"][key] != sum(
            row[key] for row in source["by_language"].values()
        ):
            raise ValueError("Source-count totals disagree")
    return source


def load_source_lines():
    raw = os.environ.get("ORG_SOURCE_LINES", "")
    if len(raw) > 64000:
        raise ValueError("Source-count aggregate exceeds size limit")
    return validate_source_lines(json.loads(raw))


def source_markdown(source):
    total = source["totals"]
    rows = sorted(
        source["by_language"].items(), key=lambda item: (-item[1]["code"], item[0])
    )
    result = f"""

## Languages and code lines

{source["repository_count"]} Jerome-Group repositories · all authors · cloc 2.10.
Collected {source["updated"]}.

{total["code"]:,} code lines across {total["files"]:,} classified files.
{total["comment"]:,} comment lines and {total["blank"]:,} blank lines.

| Language | Code | Comment | Blank | Files |
| --- | ---: | ---: | ---: | ---: |
"""
    for name, counts in rows:
        result += f"| {name} | {counts['code']:,} | {counts['comment']:,} | {counts['blank']:,} | {counts['files']:,} |\n"
    return (
        result
        + """
Counts use the default branches of every Jerome-Group repository. cloc
classifies physical lines in source, configuration, and documentation.
Dependency and build directories and recognized generated files are excluded.
Duplicate files count separately. Symlinks and submodule targets are skipped.
The published counts are combined across the organisation.
"""
    )


def markdown(snapshot, updated):
    result = f"""# Organisation activity snapshot

Updated {updated}. Public Jerome-Group repositories; all contributors, including bots.

| All-time metric | Count |
| --- | ---: |
| PRs opened | {snapshot["counts"][0]} |
| PRs merged | {snapshot["counts"][1]} |
| Distinct linked issues resolved | {snapshot["counts"][2]} |

A linked resolution is a currently closed public organisation issue referenced by a merged
public organisation PR, with its latest closure at or after that merge. Each issue counts once.
This measures linkage, not causal proof or who clicked Close. Links and reopened issues can
change historical totals. Deleted records and repositories no longer public are excluded.

The calendar spans {snapshot["start"]} to {snapshot["end"]} inclusive, in UTC. Each issue opening,
PR opening, PR merge and distinct linked resolution counts as one event. It is not GitHub's
personal contribution calendar; commits, reviews and comments are not included.
Recent activity shows the two latest events from the same complete collection.

Daily scheduled refreshes may be delayed by GitHub. Failed collection keeps the previous
snapshot and its timestamp. Historical snapshots contain information public when collected.

## Recent activity

"""
    for item in snapshot["recent"]:
        title = (
            html.escape(item["title"])
            .replace("[", "&#91;")
            .replace("]", "&#93;")
            .replace("\n", " ")
            .replace("\r", " ")
        )
        result += f"- {item['date'][:10]} · {item['action']} · [{item['repository']}#{item['number']}: {title}]({item['url']})\n"
    result += (
        "\n## Declared assistance\n\n| Merged PR category | Count |\n| --- | ---: |\n"
    )
    for label, count in snapshot["assistance"].items():
        result += f"| {label} | {count} |\n"
    result += (
        "\nEach merged PR counts once, using only Assisted-by entries in its final contiguous "
        "trailer block. Claude/Anthropic names map to Claude; Codex/OpenAI/GPT and o1/o3/o4 "
        "names map to Codex / OpenAI. Both means both families were declared. Other / mixed "
        "covers other models and contradictory declarations. Unassisted requires explicit none; "
        "missing trailers are Undeclared, including unlabelled bot PRs. Percentages use all "
        "merged public PRs as the denominator. PR bodies can be edited retrospectively. "
        "This is model-family attribution, not proof of the application used, effort, code volume "
        "or authorship share. Commit trailers are not counted separately.\n"
    )
    result += "\n## Included public repositories\n\n"
    result += "\n".join(
        f"- [{name}](https://github.com/{name})" for name in snapshot["repositories"]
    )
    return result + source_markdown(snapshot["source_lines"])


def render_snapshot(output, collected, source, now):
    snapshot = summarize(*collected, now.date())
    snapshot["source_lines"] = source
    updated = now.strftime("%d %b %Y %H:%M UTC")
    snapshot["updated"] = updated
    files = {
        "counters.svg": counters(snapshot, updated),
        "calendar.svg": calendar(snapshot),
        "activity.svg": activity(snapshot),
        "languages.svg": languages(source),
        "world.svg": render_world(snapshot),
        "world-mobile.svg": render_world(snapshot, mobile=True),
        "assistance.svg": assistance(snapshot),
        "README.md": markdown(snapshot, updated),
        "snapshot.json": json.dumps(snapshot, indent=2) + "\n",
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (output / name).write_text(content, encoding="utf-8")


def main():
    source = load_source_lines()
    render_snapshot(
        Path(sys.argv[1]), collect(), source, dt.datetime.now(dt.timezone.utc)
    )


if __name__ == "__main__":
    main()
