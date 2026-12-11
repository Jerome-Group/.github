"""Check every published community-policy route from both public entry pages."""

import json
from pathlib import Path
import re
import tempfile
import shutil

SOURCES = ("README.md", "profile/README.md")
POLICIES = ("CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md")
PUBLIC_MAIN = "https://github.com/Jerome-Group/.github/blob/main/"


def routes(root):
    result = {}
    for source, prefix in (("README.md", ""), ("profile/README.md", PUBLIC_MAIN)):
        links = re.findall(
            r"\]\(([^)]+)\)", (root / source).read_text(encoding="utf-8")
        )
        for name in POLICIES:
            if prefix + name not in links or not (root / name).is_file():
                raise ValueError(f"{source} must lead to {name}")
        result[source] = list(POLICIES)
    return result


def check_routes(root, scratch):
    observed = routes(root)
    # Remove each route in turn from the actual entry page in an isolated tree.
    fixture = scratch / "community"
    (fixture / "profile").mkdir(parents=True)
    for name in (*POLICIES, *observed):
        shutil.copyfile(root / name, fixture / name)
    rejected = []
    for page in observed:
        source = fixture / page
        original = source.read_text(encoding="utf-8")
        for name in POLICIES:
            target = (PUBLIC_MAIN if page.startswith("profile/") else "") + name
            source.write_text(original.replace(f"]({target})", "](retired-policy.md)"))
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
