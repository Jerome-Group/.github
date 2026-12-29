"""Check every published community-policy route from both public entry pages."""

import json
from pathlib import Path
import re
import tempfile
import shutil

SCHEMA = "profile/verification/schema.json"
PROFILE = json.loads(
    (Path(__file__).resolve().parents[1] / "verification/schema.json").read_text()
)["entry"]
PAGES = tuple(dict.fromkeys(("README.md", PROFILE)))
SOURCES = ("profile/layout.py", SCHEMA) + (
    ("README.md",) if PROFILE != "README.md" else ()
)
POLICIES = ("CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md")
PUBLIC_MAIN = "https://github.com/Jerome-Group/.github/blob/main/"


def routes(root):
    result = {}
    for source in PAGES:
        path = root / source
        text = path.read_text(encoding="utf-8")
        profile = source == PROFILE
        prefix = PUBLIC_MAIN if profile else ""
        links = (
            re.findall(r'<a href="([^"]+)">', text)
            if profile
            else re.findall(r"\]\(([^)]+)\)", text)
        )
        for name in POLICIES:
            if prefix + name not in links or not (root / name).is_file():
                raise ValueError(f"{source} must lead to {name}")
        result[source] = list(POLICIES)
    return result


def check_routes(root, scratch):
    observed = routes(root)
    fixture = scratch / "community"
    (fixture / "profile").mkdir(parents=True)
    for name in (*POLICIES, *observed):
        shutil.copyfile(root / name, fixture / name)
    rejected = []
    for page in observed:
        source = fixture / page
        original = source.read_text(encoding="utf-8")
        for name in POLICIES:
            target = PUBLIC_MAIN + name if page == PROFILE else name
            source.write_text(original.replace(target, "retired-policy.md"))
            try:
                routes(fixture)
            except ValueError as error:
                if str(error) != f"{page} must lead to {name}":
                    raise
                rejected.append([page, name])
            else:
                raise ValueError(f"Broken link survived: {page} to {name}")
            finally:
                source.write_text(original)
    return {"routes": observed, "rejected_broken_routes": rejected}


def verify(root):
    with tempfile.TemporaryDirectory(prefix="community-check-") as temp:
        print(json.dumps(check_routes(root, Path(temp)), indent=2))
