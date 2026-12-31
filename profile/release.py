"""Check the documented public surface without credentials or a graphics runtime."""

import base64
from collections import Counter
import hashlib
import json
import re
from xml.etree import ElementTree as ET

import layout
from records import PROJECTS, encoded, text_view, times

SVG = "{http://www.w3.org/2000/svg}"
HREF = "{http://www.w3.org/1999/xlink}href"
TAGS = set(
    "svg title defs path image style g rect use polyline linearGradient radialGradient stop circle polygon ellipse mask".split()
)
ATTRIBUTES = set(
    "id width height viewBox role preserveAspectRatio fill stroke stroke-width opacity points stroke-linejoin stroke-linecap transform display aria-label mask d x y x2 y2 r cx cy rx ry stop-color stop-opacity offset".split()
) | {HREF}
EMBED = "data:image/webp;base64,"
MAX_FILE = 9 * 1024**2
MAX_RELEASE = 96 * 1024**2


def canonical(obj):
    return (
        json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()


def articles(data):
    result = {"snapshot.json": encoded(data), "README.md": text_view(data).encode()}
    result.update({name: text.encode() for name, text in layout.articles(data).items()})
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return canonical({"version": 2, "sha256": {k: digest(v) for k, v in files.items()}})


def photo(value):
    if not value.startswith(EMBED):
        raise ValueError("Only an embedded WebP plate is allowed")
    raw = base64.b64decode(value[len(EMBED) :], validate=True)
    if (
        raw[:4] != b"RIFF"
        or int.from_bytes(raw[4:8], "little") + 8 != len(raw)
        or raw[8:16] != b"WEBPVP8 "
        or raw[23:26] != b"\x9d\x01\x2a"
    ):
        raise ValueError("Malformed plate")


def svg(name, payload, percent):
    if not 0 < len(payload) <= MAX_FILE or b"<!" in payload or b"<?" in payload:
        raise ValueError("Invalid SVG envelope")
    root = ET.fromstring(payload.decode("utf-8"))
    if (
        root.tag != SVG + "svg"
        or int(root.get("width", 0)) != round(4096 * percent / 100)
        or not 0 < int(root.get("height", 0)) <= 4096
    ):
        raise ValueError(f"Incorrect dimensions for {name}")
    labels = []
    images = 0
    ids = set()
    references = set()
    for node in root.iter():
        key = node.tag.removeprefix(SVG)
        if node.tag != SVG + key or key not in TAGS or set(node.attrib) - ATTRIBUTES:
            raise ValueError(f"Unexpected graphic element in {name}")
        if node.get("id"):
            if node.get("id") in ids:
                raise ValueError("Duplicate graphic ID")
            ids.add(node.get("id"))
        if key == "style":
            if not re.fullmatch(
                r"@media \(max-width:\d{1,3}px\)\{#regular\{display:none\}#compact\{display:inline\}\}",
                node.text or "",
            ):
                raise ValueError("Unexpected graphic styles")
        elif key != "title" and (node.text or "").strip():
            raise ValueError("Unexpected graphic content")
        if (node.tail or "").strip():
            raise ValueError("Unexpected trailing content")
        if key == "image":
            photo(node.get(HREF, ""))
            images += 1
        elif key == "use":
            link = node.get(HREF, "")
            if not re.fullmatch(r"#[a-z]+\d+", link):
                raise ValueError("Use only a local glyph")
            references.add(link[1:])
        elif HREF in node.attrib:
            raise ValueError("Unexpected source")
        for field in ("fill", "stroke", "mask"):
            if field in node.attrib and not re.fullmatch(
                r"#[a-fA-F0-9]{6}|none|url\(#[a-zA-Z]+\)", node.get(field)
            ):
                raise ValueError("Unexpected paint source")
        if node.get("aria-label"):
            if key != "g" or node.find(SVG + "use") is None:
                raise ValueError("Missing outlined label")
            labels.append(node.get("aria-label"))
    gap = name.startswith("table-gap-")
    if gap:
        if references or labels or root.findtext(SVG + "title"):
            raise ValueError("Unexpected copy in table background")
    elif not references or not references.issubset(ids) or not labels:
        raise ValueError("Missing glyphs")
    if images != int(not name.startswith(("nav-", "policy-"))):
        raise ValueError(f"Missing or duplicate plate in {name}")

    def copy(group):
        return [
            node.get("aria-label") for node in group.iter() if node.get("aria-label")
        ]

    wide = root.find(f".//{SVG}g[@id='regular']")
    compact = root.find(f".//{SVG}g[@id='compact']")
    if (wide is None) != (compact is None):
        raise ValueError("Incomplete alternative typesetting")
    main = labels if wide is None else copy(wide)
    if root.findtext(SVG + "title") != " · ".join(main):
        raise ValueError(f"Mismatched title in {name}")
    return [main] if compact is None else [main, copy(compact)]


def required(data):
    utc, sgt = times(data)
    yield (
        "atrium",
        [
            "Jerome",
            "Queck",
            "JEROME GROUP",
            utc.strftime("%d %b %Y  %H:%M"),
            "UTC",
            sgt.strftime("%d %b %Y  %H:%M"),
            "SGT",
        ],
    )
    for name, url in zip(
        ("academic-os", "formalith", "ntulearn", "alperin"), PROJECTS, strict=True
    ):
        p = data["projects"][url]
        yield name, [f"{p['merged']:,} merged", f"{p['stars']:,}"]
    months = data["months"]
    yield (
        "clock",
        [
            "Merge clock",
            f"{data['merged']:,}",
            f"{sum(months.values()):,}",
            *(f"{v:,}" for v in months.values()),
        ],
    )
    lines = sorted(data["languages"].items(), key=lambda kv: (-kv[1], kv[0]))
    if len(lines) > 10:
        lines = lines[:9] + [("Other", sum(n for _, n in lines[9:]))]
    yield (
        "languages",
        [
            "Languages",
            f"{data['code_lines']:,}",
            *(token for lang, n in lines for token in [lang, f"{n:,}"]),
        ],
    )
    yield "ocean", [f"{sum(len(g['prs']) for g in data['upstream']):,} merged PRs"]
    if data["upstream"]:
        yield "table-head", ["REPOSITORY", "STARS", "MERGED", "PULL REQUESTS"]
    for variant in ("", "-phone"):
        for group in data["upstream"]:
            name = group["repo"]
            slug = layout.shelf(name)
            merged = f"{len(group['prs']):,}" + (" merged" if variant else "")
            yield slug + variant, [name, f"{group['stars']:,}", merged]
            for n in group["prs"]:
                comma = "," if n != group["prs"][-1] else ""
                yield f"{slug}-{n}{variant}", [f"#{n}{comma}"]


def images(data, art):
    targets = layout.assets(data)
    if set(art) != set(targets) or sum(map(len, art.values())) > MAX_RELEASE:
        raise ValueError("Incomplete or oversized artwork")
    observed = {k: svg(k, payload, targets[k]) for k, payload in art.items()}
    for slug, labels in required(data):
        for theme in layout.THEMES:
            key = slug + "-" + theme + ".svg"
            if any(Counter(labels) - Counter(tokens) for tokens in observed[key]):
                raise ValueError(f"Data does not match {key}")


def materialize(data, art, folder):
    images(data, art)
    files = {**articles(data), **{"art/" + name: value for name, value in art.items()}}
    files["manifest.json"] = manifest(files)
    folder.mkdir()
    (folder / "art").mkdir()
    for name, content in files.items():
        (folder / name).write_bytes(content)


def inspect(folder):
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError("Expected release directory")
    inventory = {}
    size = 0
    for f in folder.rglob("*"):
        if f.is_symlink():
            raise ValueError("Unexpected linked file")
        if f == folder / "art" and f.is_dir():
            continue
        n = f.stat().st_size
        size += n
        if not f.is_file() or n > MAX_FILE or size > MAX_RELEASE:
            raise ValueError("Invalid release entry")
        inventory[f.relative_to(folder).as_posix()] = f.read_bytes()
    supplied = inventory.pop("manifest.json")
    if supplied != manifest(inventory):
        raise ValueError("Release digest mismatch")
    data = json.loads(inventory["snapshot.json"])
    for name, content in articles(data).items():
        if inventory.pop(name) != content:
            raise ValueError("Rendered records differ")
    if any(not path.startswith("art/") for path in inventory):
        raise ValueError("Unexpected payload")
    images(data, {path[4:]: value for path, value in inventory.items()})
    return {
        "status": "verified",
        "as_of": data["as_of"],
        "art": len(inventory),
        "bytes": size,
        "manifest": digest(supplied),
    }
