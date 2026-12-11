#!/usr/bin/env python3
"""Execute a source-bound public subsystem model, runtime replay and controls."""

import argparse
import hashlib
import importlib
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "profile/scripts"))
OWNERS = (
    "public-activity",
    "profile-rendering",
    "snapshot-publication",
    "community-files",
)


def sources(owner, suite, product_inputs):
    checks = "profile/checks/"
    required = {checks + "formal.py", checks + suite + ".py"}
    if owner != "community-files":
        required.update({checks + "support.py", checks + "public_fixture.py"})
    required.update(product_inputs)
    manifest = ROOT / ".agents/skills" / owner / "source.sha256"
    pins = {}
    for line in manifest.read_text().splitlines():
        digest, path = line.split("  ", 1)
        if path in pins:
            raise ValueError(f"Duplicate source binding: {path}")
        pins[path] = digest
    if set(pins) != required:
        raise ValueError(
            f"Source manifest differs from suite inputs: {sorted(set(pins) ^ required)}"
        )
    for path, expected in pins.items():
        actual = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(
                f"Source drift: {path} ({actual}); inspect the change, replay, then update the binding"
            )
    return len(pins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True, choices=OWNERS)
    owner = parser.parse_args().owner
    suite = owner.replace("-", "_")
    suite_module = importlib.import_module(suite)
    try:
        count = sources(owner, suite, suite_module.SOURCES)
        suite_module.verify(ROOT)
        print(f"PASS {owner}: {count} verified SHA-256 source bindings")
    except (ValueError, RuntimeError, OSError) as error:
        sys.exit(f"FAIL {owner}: {error}")
