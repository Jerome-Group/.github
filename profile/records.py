"""The public projection contains totals and links to public work only."""

import datetime as dt
import json
import re

OWNERS = ("jerome-queck", "Jerome-Group")
PROJECTS = {
    "Jerome-Group/academic-os": (
        "Academic OS",
        "Coursework, research and deadlines in one place.",
    ),
    "Jerome-Group/formalith": (
        "Formalith",
        "Read papers, test ideas and write proofs on Mac.",
    ),
    "Jerome-Group/ntulearn": (
        "NTULearn",
        "Sync course files, recordings and transcripts.",
    ),
    "jerome-queck/alperins-weight-conjecture": (
        "Alperin’s weight conjecture",
        "A proof in Lean 4 for finite groups.",
    ),
}
SOCIALS = {
    "Website": "https://jeromegroup.org/",
    "LinkedIn": "https://www.linkedin.com/in/jeromequeck",
    "Instagram": "https://www.instagram.com/jeromequeck/",
    "X": "https://x.com/jeromeq2004",
}


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value
    ):
        raise ValueError("Expected a UTC timestamp")
    return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=dt.timezone.utc
    )


def window(now):
    stop = now.year * 12 + now.month
    return {f"{m // 12:04}-{m % 12 + 1:02}": 0 for m in range(stop - 6, stop)}


def owner(repo):
    if (
        not isinstance(repo, str)
        or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo
        )
        or repo.split("/")[1] in {".", ".."}
    ):
        raise ValueError("Invalid repository")
    return repo.split("/")[0].lower()


def exact(obj, fields):
    if type(obj) is not dict or set(obj) != set(fields.split()):
        raise ValueError("Unexpected record fields")


def count(value):
    if type(value) is not int or not 0 <= value < 10**12:
        raise ValueError("Invalid count")
    return value


def validate(data):
    exact(
        data,
        "version as_of repositories merged months languages code_lines projects upstream",
    )
    now = timestamp(data["as_of"])
    if count(data["version"]) != 2 or count(data["repositories"]) < len(PROJECTS):
        raise ValueError("Incomplete inventory")
    monthly = data["months"]
    if (
        not isinstance(monthly, dict)
        or sorted(monthly) != list(window(now))
        or sum(map(count, monthly.values())) > count(data["merged"])
    ):
        raise ValueError("Expected six UTC months")
    lines = data["languages"]
    if (
        not isinstance(lines, dict)
        or not lines
        or any(not re.fullmatch(r"[\w ()+.,/#'&:@\-]{1,64}", k) for k in lines)
    ):
        raise ValueError("Invalid language")
    if (
        sum(map(count, lines.values())) != count(data["code_lines"])
        or not data["code_lines"]
    ):
        raise ValueError("Inconsistent code total")
    projects = data["projects"]
    if not isinstance(projects, dict) or projects.keys() != PROJECTS.keys():
        raise ValueError("Missing public project")
    for item in projects.values():
        exact(item, "merged stars")
        count(item["stars"])
    if sum(count(p["merged"]) for p in projects.values()) > data["merged"]:
        raise ValueError("Inconsistent project counts")
    external = data["upstream"]
    if not isinstance(external, list):
        raise ValueError("Invalid upstream list")
    seen = set()
    for group in external:
        exact(group, "repo stars prs")
        name = group["repo"]
        if owner(name) in {x.lower() for x in OWNERS} or name.casefold() in seen:
            raise ValueError("Owned or duplicate upstream")
        seen.add(name.casefold())
        count(group["stars"])
        prs = group["prs"]
        if (
            not isinstance(prs, list)
            or not prs
            or any(count(n) < 1 for n in prs)
            or prs != sorted(set(prs))
        ):
            raise ValueError("Expected unique, ordered PR numbers")
    if sorted(external, key=order) != external:
        raise ValueError("Unsorted upstream projects")
    return data


def order(item):
    return (-len(item["prs"]), item["repo"].casefold())


def encoded(data):
    return (
        json.dumps(validate(data), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()


def times(data):
    utc = timestamp(data["as_of"])
    return utc, utc.astimezone(dt.timezone(dt.timedelta(hours=8)))


def text_view(data):
    utc, sgt = times(validate(data))
    out = [
        "# Jerome Queck · Jerome Group",
        "",
        f"Updated {utc:%d %b %Y, %H:%M:%S} UTC · {sgt:%d %b %Y, %H:%M:%S} SGT",
        "",
        " · ".join(f"[{name}]({url})" for name, url in SOCIALS.items()),
        "",
        "## Projects",
        "",
    ]
    for repo, (name, why) in PROJECTS.items():
        p = data["projects"][repo]
        out.append(
            f"- [{name}](https://github.com/{repo}) · {why} {p['merged']:,} merged PRs · {p['stars']:,} stars"
        )
    out += [
        "",
        "## Pull requests",
        "",
        f"**{data['merged']:,} merged** across {data['repositories']:,} public and private repositories owned by jerome-queck and Jerome-Group. Includes all authors. Excludes forks and work in other owners’ repositories.",
        "",
        "### Merge clock",
        "",
        "The current UTC month is partial.",
        "",
        "| Month | Merged PRs |",
        "| --- | ---: |",
    ]
    for month, n in sorted(data["months"].items()):
        out.append(f"| {month} | {n:,} |")
    out += [
        "",
        "## Languages",
        "",
        f"**{data['code_lines']:,} code lines** on the same repositories’ default branches. Counts use cloc 2.10. They include classified markup, data and configuration, exclude comments and blank lines, skip known generated and dependency directories, and count duplicates. All authors are included.",
        "",
        "| Language | Code lines |",
        "| --- | ---: |",
    ]
    for name, n in sorted(data["languages"].items(), key=lambda kv: (-kv[1], kv[0])):
        out.append(f"| {name} | {n:,} |")
    total = sum(len(g["prs"]) for g in data["upstream"])
    out += [
        "",
        "## Open-source contributions",
        "",
        f"**{total:,} merged** public pull requests by jerome-queck in other owners’ repositories. Stars are measured at refresh time.",
        "",
    ]
    if data["upstream"]:
        out.extend(
            [
                "| Repository | Stars | Merged | Pull requests |",
                "| --- | ---: | ---: | --- |",
            ]
        )
    for row in data["upstream"]:
        repo = row["repo"]
        url = f"https://github.com/{repo}"
        links = ", ".join(f"[#{n}]({url}/pull/{n})" for n in row["prs"])
        out.append(
            f"| [{repo}]({url}) | {row['stars']:,} | {len(row['prs']):,} | {links} |"
        )
    return "\n".join(out).rstrip() + "\n"
