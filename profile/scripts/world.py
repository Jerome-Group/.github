"""Continuous organisation ledger, matching the personal profile world geometry.

Only aggregate source-line data may include private repositories. Public activity
arrives already filtered by the collector; this module performs no network IO.
"""

import datetime as dt
import html
import math
import textwrap
from urllib.parse import urlsplit

COBALT = "#efad62"
BLUE = "#c9b2a6"
RULE = "#795451"
INK = "#f4dfb5"


def measure(value, size, role="body"):
    return len(str(value)) * size * (0.61 if role == "mono" else 0.56)


def text(value, x, y, size=24, role="body", color=INK, max_width=None, anchor="start"):
    families = {
        "display": "Georgia,serif",
        "body": "Arial,sans-serif",
        "mono": "ui-monospace,monospace",
    }
    fit = ""
    if max_width is not None and measure(value, size, role) > max_width:
        fit = f' textLength="{max_width}" lengthAdjust="spacingAndGlyphs"'
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-family="{families[role]}" '
        f'fill="{color}" text-anchor="{anchor}"{fit}>{html.escape(str(value))}</text>'
    )


def _beam(width, y):
    return (
        f'<path d="M0 {y}H{width}v12H0z" fill="#422d34"/>'
        f'<path d="M0 {y + 2}H{width}M0 {y + 10}H{width}" stroke="#a8785e" stroke-width="2"/>'
        f'<path d="M12 {y + 12}v19m{width - 24} 0v-19" stroke="#795451" stroke-width="5"/>'
    )


def _counts(snapshot, width, y, mobile):
    parts = [text("Public work / all time", 28, y + 55, 35, "display")]
    labels = ("PRs opened", "PRs merged", "Linked closed issues")
    pitch = (width - 56) / 3
    for index, (count, label) in enumerate(zip(snapshot["counts"], labels)):
        x = 28 if mobile else 28 + pitch * index
        baseline = y + 130 + (index * 92 if mobile else 0)
        parts += [
            text(
                f"{count:,}",
                x,
                baseline,
                53,
                "display",
                COBALT,
                max_width=140 if mobile else pitch - 12,
            ),
            text(
                label,
                185 if mobile else x,
                baseline - 8 if mobile else baseline + 33,
                23 if mobile else 22,
                max_width=267 if mobile else pitch - 12,
            ),
        ]
    if mobile:
        y += 185
    return "".join(parts), y + 195


def _cadence(snapshot, width, y, mobile):
    months = snapshot["merge_months"]
    maximum = max(months.values(), default=0) or 1
    parts = [
        text("The merge clock", 28, y + 53, 37, "display"),
        text(
            "Public PR merges / UTC months",
            28,
            y + 89,
            22,
            color=BLUE,
            max_width=width - 56,
        ),
    ]
    minimum_pitch = (
        max(
            [measure(month, 18 * 0.72, "mono") for month in months]
            + [measure(count, 20 * 0.72, "mono") for count in months.values()]
            + [1]
        )
        + 8
    )
    columns = (
        min(len(months), 5 if mobile else 8, max(1, int((width - 56) / minimum_pitch)))
        or 1
    )
    pitch = (width - 56) / columns
    rows = max(1, math.ceil(len(months) / columns))
    row_height = 204
    for index, (month, count) in enumerate(months.items()):
        row, column = divmod(index, columns)
        x = 28 + column * pitch
        baseline = y + 245 + row * row_height
        height = count / maximum * 110
        parts += [
            (
                f'<rect x="{x}" y="{baseline - height}" width="{pitch * 0.62}" height="{height}" fill="{COBALT}"/>'
                if count
                else ""
            ),
            text(count, x, baseline - 15 - height, 20, "mono", max_width=pitch - 8),
            text(month, x, baseline + 30, 18, "mono", max_width=pitch - 8),
        ]
    footer = y + 313 + (rows - 1) * row_height
    parts += [
        text(
            f"{snapshot['start']} to {snapshot['end']}",
            28,
            footer,
            20,
            "mono",
            BLUE,
            max_width=width - 56,
        ),
        text(
            "Current month partial; all public repositories.",
            28,
            footer + 31,
            20,
            color=BLUE,
            max_width=width - 56,
        ),
    ]
    return "".join(parts), footer + 64


def _activity_mix(snapshot, width, y):
    kinds = snapshot["event_kinds"]
    labels = tuple((label, label) for label in kinds)
    colors = ("#eeb36e", "#b77b70", "#82a8b1", "#c1a57b", "#806d8a")
    total = sum(kinds.values())
    cx, cy, radius = 105, y + 198, 67
    parts = [
        text("Activity mix", 28, y + 54, 36, "display"),
        text(
            "Public issue and PR events / selected UTC dates",
            28,
            y + 87,
            20,
            color=BLUE,
            max_width=width - 56,
        ),
    ]
    if total:
        angle = -math.pi / 2
        for (key, _), color in zip(labels, colors):
            value = kinds[key]
            if not value:
                continue
            span = 2 * math.pi * value / total
            if value == total:
                parts.append(
                    f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" stroke-width="26"/>'
                )
            else:
                end = angle + span
                x1, y1 = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
                x2, y2 = cx + radius * math.cos(end), cy + radius * math.sin(end)
                parts.append(
                    f'<path d="M{x1:.2f} {y1:.2f} A{radius} {radius} 0 {int(span > math.pi)} 1 {x2:.2f} {y2:.2f}" fill="none" stroke="{color}" stroke-width="26"/>'
                )
                angle = end
        parts.append(text("100%", cx, cy + 7, 22, "mono", anchor="middle"))
    else:
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{RULE}" stroke-width="3"/>'
        )
        parts.append(text("No records", cx, cy + 7, 18, anchor="middle"))
    for i, ((key, label), color) in enumerate(zip(labels, colors)):
        row = y + 129 + i * 43
        parts.append(
            f'<rect x="202" y="{row - 13}" width="11" height="11" fill="{color}"/>'
        )
        parts.append(text(label, 220, row, 18, max_width=width - 248))
        value = kinds[key]
        percent = value / total * 100 if total else 0
        percentage = "<0.1" if 0 < percent < 0.05 else f"{percent:.1f}"
        number = f"{value:,}" + (f" ({percentage}%)" if total else "")
        parts.append(text(number, width - 28, row + 20, 17, "mono", anchor="end"))
    return "".join(parts), y + 375


def _calendar(snapshot, width, y, mobile):
    days = snapshot["days"]
    start = dt.date.fromisoformat(snapshot["start"])
    end = dt.date.fromisoformat(snapshot["end"])
    sunday = start - dt.timedelta(days=(start.weekday() + 1) % 7)
    maximum = max(days.values(), default=0)
    palette = ("#302a3a", "#61454e", "#99705d", "#c69060", "#f2b768")
    columns = 18 if mobile else 36
    cell = 19 if mobile else 21
    pitch = 23
    weeks = (end - sunday).days // 7 + 1
    panels = (weeks + columns - 1) // columns
    parts = [
        text(
            "Public activity calendar",
            28,
            y + 54,
            33,
            "display",
            max_width=width - 56,
        ),
        text(f"{start} to {end}", 28, y + 86, 20, "mono", color=BLUE),
    ]
    last_panel_weeks = weeks - (panels - 1) * columns
    last_rows = 7 if last_panel_weeks > 1 else (end.weekday() + 1) % 7 + 1
    for panel in range(panels):
        for label, row in (("M", 1), ("W", 3), ("F", 5)):
            if panel == panels - 1 and row >= last_rows:
                continue
            parts.append(
                text(label, 24, y + 130 + panel * 205 + row * pitch, 14, "mono", BLUE)
            )
    marker = start.replace(day=1)
    while marker <= end:
        visible = max(marker, start)
        week = (visible - sunday).days // 7
        panel, col = divmod(week, columns)
        parts.append(
            text(
                f"{marker:%b}",
                32 + col * pitch,
                y + 108 + panel * 205,
                15,
                "mono",
                BLUE,
            )
        )
        marker = (marker.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    date = start
    while date <= end:
        week = (date - sunday).days // 7
        panel, col = divmod(week, columns)
        row = (date.weekday() + 1) % 7
        x, yy = 32 + col * pitch, y + 115 + panel * 205 + row * pitch
        count = days.get(str(date), 0)
        level = 0 if count == 0 else min(4, 1 + (count - 1) * 4 // maximum)
        parts.append(
            f'<rect x="{x}" y="{yy}" width="{cell}" height="{cell}" fill="{palette[level]}"><title>{date}: {count} records</title></rect>'
        )
        date += dt.timedelta(days=1)
    legend_y = y + 115 + (panels - 1) * 205 + last_rows * pitch + 20
    parts.append(text("0 to daily peak", 28, legend_y + 17, 19, color=BLUE))
    for i, color in enumerate(palette):
        parts.append(
            f'<rect x="{190 + i * 26}" y="{legend_y}" width="20" height="20" fill="{color}"/>'
        )
    return "".join(parts), legend_y + 50


def _languages(snapshot, width, y):
    source = snapshot["source_lines"]
    rows = sorted(
        source["by_language"].items(), key=lambda item: (-item[1]["code"], item[0])
    )
    shown = rows[:10]
    maximum = max((row["code"] for _, row in shown), default=0) or 1
    parts = [
        text("Languages / code lines", 28, y + 48, 32, "display", max_width=width - 56),
        text(
            f"{source['repository_count']} repositories / public + private / all authors",
            28,
            y + 80,
            18,
            color=BLUE,
            max_width=width - 56,
        ),
    ]
    cursor = y + 122
    for name, row in shown:
        parts += [
            text(name, 28, cursor, 20, max_width=width - 185),
            text(f"{row['code']:,}", width - 28, cursor, 19, "mono", anchor="end"),
            f'<rect x="28" y="{cursor + 10}" width="{(width - 56) * row["code"] / maximum:.3f}" height="5" fill="{COBALT}"/>',
        ]
        cursor += 43
    if not rows:
        parts.append(text("No classified code lines", 28, cursor, 20))
        cursor += 40
    other = sum(row["code"] for _, row in rows[10:])
    if len(rows) > 10:
        parts.append(
            text(
                f"Other: {other:,} code lines",
                28,
                cursor,
                18,
                color=BLUE,
                max_width=width - 56,
            )
        )
        cursor += 31
    total = source["totals"]
    for label in (
        f"{total['code']:,} code / {total['files']:,} classified files",
        f"{total['comment']:,} comments / {total['blank']:,} blank lines",
        "Repository contents / not authorship or effort.",
    ):
        parts.append(text(label, 28, cursor, 17, color=BLUE, max_width=width - 56))
        cursor += 28
    return "".join(parts), cursor + 16


def _recent(snapshot, width, y, mobile):
    parts = [text("Recent public work", 28, y + 54, 35, "display")]
    cursor = y + 100
    for item in snapshot["recent"][:2]:
        url = item["url"]
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "github.com":
            raise ValueError("Recent event must link to public GitHub")
        parts.append(f'<a href="{html.escape(url, quote=True)}">')
        for line in textwrap.wrap(
            item["title"], width=33 if mobile else 70, max_lines=2, placeholder="…"
        ):
            parts.append(text(line, 28, cursor, 23, max_width=width - 56))
            cursor += 30
        label = f"{item['repository']}#{item['number']}"
        parts.append(
            text(label, 28, cursor + 5, 19, "mono", COBALT, max_width=width - 56)
        )
        parts.append("</a>")
        parts.append(
            text(
                f"{item['action']} / {item['date'][:10]}",
                28,
                cursor + 34,
                19,
                color=BLUE,
                max_width=width - 56,
            )
        )
        cursor += 80
    if not snapshot["recent"]:
        parts.append(text("No public events recorded.", 28, cursor, 22))
        cursor += 40
    return "".join(parts), cursor + 5


def render_world(snapshot, mobile=False):
    """Return an accessible, static 900px or 480px organisation ledger SVG."""
    width = 480 if mobile else 900
    parts = [_beam(width, 0)]
    y = 8
    for section in (_counts, _cadence, _activity_mix, _calendar):
        args = (
            (snapshot, width, y + 8, mobile)
            if section != _activity_mix
            else (snapshot, width, y + 8)
        )
        body, y = section(*args)
        parts.append(body)
    parts.append(_beam(width, y))
    body, y = _languages(snapshot, width, y + 8)
    parts.append(body)
    parts.append(_beam(width, y))
    body, y = _recent(snapshot, width, y + 8, mobile)
    parts.append(body)
    parts.append(
        text(
            "Collected " + snapshot["updated"],
            28,
            y + 30,
            19,
            "mono",
            BLUE,
            max_width=width - 56,
        )
    )
    height = y + 70
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="world-title world-desc">'
        '<title id="world-title">Jerome-Group organisation ledger</title>'
        '<desc id="world-desc">Public pull request and issue activity; aggregate source lines '
        "across public and private repositories. Native links and full event titles in the snapshot.</desc>"
        f'<rect width="{width}" height="{height}" fill="#211b29"/>'
        f'<path d="M0 0h18v{height}H0zM{width - 18} 0h18v{height}h-18z" fill="#392833"/>'
        f'<path d="M16 0v{height}M{width - 16} 0v{height}" stroke="#805750" stroke-width="3"/>'
        + "".join(parts)
        + "</svg>"
    )
