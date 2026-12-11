"""Replay the authored workflow commands in disposable clones with a file-only remote."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap

import publication_model
from public_fixture import PAYLOADS, aggregate
from publication_model import compare_chart, graph
from support import control, mutant, replace_once, require

CHART = ".agents/skills/snapshot-publication/chart.mmd"
WORKFLOW = ".github/workflows/profile.yml"
SOURCES = (
    CHART,
    WORKFLOW,
    "profile/checks/publication_model.py",
    "profile/checks/workflow_observer.py",
    "profile/scripts/collect.py",
    "profile/scripts/dashboard.py",
    "profile/scripts/assistance.py",
    "profile/scripts/world.py",
)


def commands(workflow):
    # Parse the two ordinary Actions run-step forms in this workflow; reject unsupported step shapes.
    steps = re.split(r"(?m)^      - ", workflow)[1:]
    require(
        len(steps) == 3 and steps[0].startswith("uses: actions/checkout@"),
        "workflow step order changed",
    )
    require(
        "types: [org-profile-refresh]" in workflow
        and "if: github.repository == 'Jerome-Group/.github' && github.ref == 'refs/heads/main'"
        in workflow,
        "public refresh trigger or branch boundary changed",
    )
    require(
        "toJSON(github.event.client_payload.source_lines)" in steps[1],
        "aggregate dispatch lost",
    )
    run = []
    for step in steps[1:]:
        require(
            not re.search(r"(?m)^        (?:if|continue-on-error|shell):", step),
            "workflow step condition, shell or failure policy changed",
        )
        match = re.search(r"(?m)^        run: (.+)$", step)
        require(match is not None, "missing workflow run command")
        body = step[match.end() :].strip("\n")
        if match[1] == "|":
            require(
                all(
                    not line.strip() or line.startswith("          ")
                    for line in body.splitlines()
                ),
                "unsupported keys after workflow command",
            )
            run.append(textwrap.dedent(body))
        else:
            require(not body, "unsupported keys after workflow command")
            run.append(match[1])
    return run


class Workflow:
    def __init__(self, source, temp, scripts):
        self.root = temp
        self.remote = temp / "remote.git"
        self.scripts = scripts
        shims = temp / "fixture-bin"
        shims.mkdir()
        gh = shims / "gh"
        shutil.copyfile(source / "profile/checks/public_fixture.py", gh)
        gh.chmod(0o755)
        shutil.copyfile(
            source / "profile/checks/workflow_observer.py", shims / "sitecustomize.py"
        )
        self.env = {
            "PATH": os.pathsep.join(
                [str(shims), str(Path(sys.executable).parent), os.defpath]
            ),
            "PYTHONPATH": str(shims),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_TERMINAL_PROMPT": "0",
            "LC_ALL": "C",
            "TMPDIR": str(temp),
            "HOME": str(temp),
        }
        self.git(temp, "init", "--bare", "--initial-branch=main", str(self.remote))
        seed = temp / "authored"
        self.git(temp, "init", "--initial-branch=main", str(seed))
        self.git(seed, "config", "user.name", "Profile Fixture")
        self.git(seed, "config", "user.email", "profile@example.invalid")
        shutil.copytree(
            source / "profile/scripts",
            seed / "profile/scripts",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        self.git(seed, "add", "--", "profile")
        self.git(seed, "commit", "-m", "Authored scripts")
        self.git(seed, "push", str(self.remote), "main")
        self.main = self.git(self.remote, "rev-parse", "main")
        self.state = "[*]"
        self.observed = set()
        self.model = publication_model

    def git(self, cwd, *args):
        result = subprocess.run(
            ["git", *args], cwd=cwd, env=self.env, capture_output=True, timeout=20
        )
        require(
            result.returncode == 0,
            f"local git {args[0]}: {result.stderr.decode().strip()}",
        )
        return result.stdout.decode().strip()

    def tip(self):
        return self.git(
            self.remote,
            "for-each-ref",
            "--format=%(objectname)",
            "refs/heads/profile-data",
        )

    def run(self, case, revision=0, omitted=None):
        with tempfile.TemporaryDirectory(prefix="refresh-", dir=self.root) as directory:
            self.attempt(Path(directory), case, revision, omitted)

    def attempt(self, run, case, revision, omitted):
        checkout = run / "checkout"
        self.git(run, "clone", "--quiet", str(self.remote), str(checkout))
        output = run / "profile-data"
        trace = run / "calls.jsonl"
        source = aggregate()
        source["totals"]["code"] += revision
        source["by_language"]["Ink & Paper"]["code"] += revision
        if case == "invalid":
            source["extra"] = "fixture"
        env = {
            **self.env,
            "PROFILE_FIXTURE_CASE": case,
            "PROFILE_FIXTURE_STATE": str(run / "api.json"),
            "PROFILE_TRACE": str(trace),
            "ORG_SOURCE_LINES": json.dumps(source),
            "RUNNER_TEMP": str(run),
        }
        hook = self.remote / "hooks/pre-receive"
        if case == "push refused":
            hook.write_text("#!/bin/sh\necho 'fixture refuses push' >&2\nexit 1\n")
            hook.chmod(0o755)
        before = self.tip()
        steps = []

        def observed(target, event):
            origin = steps[-1][1] if steps else self.state
            steps.append((origin, target, event))

        generator = subprocess.run(
            ["bash", "-e", "-c", self.scripts[0]],
            cwd=checkout,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        calls = (
            [json.loads(row) for row in trace.read_text().splitlines()]
            if trace.exists()
            else []
        )
        for call in calls:
            if call == "load_source_lines":
                event = {"[*]": "dispatch", "Failed": "retry"}.get(
                    self.state, "next refresh"
                )
                observed("Validating", event)
            elif call == "collect":
                observed("Collecting", "aggregate accepted")
            elif call == "render_snapshot":
                observed("Rendering", "collection complete")
        if generator.returncode:
            failures = {
                "Expected organisation source-count aggregate": "invalid aggregate",
                "Public inventory changed": "inventory changed",
                "Recent event must link to public GitHub": "render rejected",
            }
            reason = next(
                (
                    reason
                    for symptom, reason in failures.items()
                    if symptom in generator.stderr
                ),
                None,
            )
            require(
                reason,
                f"unexpected workflow render failure: {generator.stderr.strip()}",
            )
            require(not output.exists(), "failed render left dispatch output")
            observed("Failed", reason)
        else:
            files = {
                item.name: hashlib.sha256(item.read_bytes()).hexdigest()
                for item in output.iterdir()
            }
            require(
                files.keys() == PAYLOADS, "workflow rendered an incomplete snapshot"
            )
            observed("Checking", "nine files rendered")
            if omitted:
                (output / omitted).unlink()
            (output / "unpublished-fixture.txt").write_text("not a snapshot payload")
            publisher = subprocess.run(
                ["bash", "-ex", "-c", self.scripts[1]],
                cwd=checkout,
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if hook.exists():
                hook.unlink()
            if "+ git add -- " in publisher.stderr:
                observed("Staged", "files staged")
            if publisher.returncode:
                if (
                    omitted
                    and omitted in publisher.stderr
                    and "cp:" in publisher.stderr
                ):
                    observed("Failed", "missing payload")
                elif "fixture refuses push" in publisher.stderr:
                    observed("Failed", "push refused")
                else:
                    raise ValueError(
                        f"unexpected workflow publish failure: {publisher.stderr.strip()}"
                    )
            else:
                tip = self.tip()
                require(tip, "success without a generated ref")
                captured = set(
                    self.git(self.remote, "ls-tree", "--name-only", tip).splitlines()
                )
                require(
                    captured == PAYLOADS,
                    f"published file inventory differs: {sorted(captured ^ PAYLOADS)}",
                )
                for name, expected in files.items():
                    content = subprocess.check_output(
                        ["git", "show", f"{tip}:{name}"],
                        cwd=self.remote,
                        env=self.env,
                        timeout=20,
                    )
                    require(
                        hashlib.sha256(content).hexdigest() == expected,
                        f"published bytes differ: {name}",
                    )
                if before == tip:
                    observed("Unchanged", "identical tree")
                else:
                    parents = self.git(
                        self.remote, "rev-list", "--parents", "-n1", tip
                    ).split()[1:]
                    require(
                        parents == ([before] if before else []),
                        "expected one atomic generated commit",
                    )
                    observed("Published", "remote advanced")
        actual = steps[-1][1] if steps else "unobserved"
        if actual in ("Failed", "Unchanged"):
            require(
                self.tip() == before,
                "previous generated ref changed after failure or no-op",
            )
        require(
            self.git(self.remote, "rev-parse", "main") == self.main,
            "publication moved authored main",
        )
        expected = self.model.path(self.state, case)
        require(
            steps == expected,
            f"workflow/model trace differs for {case}: expected {expected}, observed {steps}",
        )
        self.observed.update(steps)
        self.state = actual


def verify(root):
    shell = commands((root / WORKFLOW).read_text())
    chart = (root / CHART).read_text()
    edges = graph()
    compare_chart(chart, edges)
    with tempfile.TemporaryDirectory(prefix="profile-publish-") as directory:
        temp = Path(directory)
        worker = Workflow(root, temp, shell)
        worker.run("publish")
        worker.run("identical")
        worker.run("invalid")
        worker.run("changed")
        worker.run("render error")
        for name in sorted(PAYLOADS):
            worker.run("missing", 1, omitted=name)
        worker.run("push refused", 1)
        worker.run("publish", 1)
        require(
            worker.observed == edges,
            f"unreplayed chart transitions: {sorted(edges ^ worker.observed)}",
        )
        print(
            f"Model/runtime agreement: 28 bounded paths, {len(edges)} transitions replayed, 9 singleton omissions, "
            "orphan creation, no-op, failed push and recovery on local Git"
        )
        worker.model = mutant(
            publication_model,
            '"identical": ("Unchanged", "identical tree")',
            '"identical": ("Published", "remote advanced")',
        )
        control(
            "model predicts a commit for identical bytes",
            lambda: worker.run("identical", 1),
            "workflow/model trace differs for identical",
        )
        worker.model = publication_model
        altered = replace_once(shell[1], "world-mobile.svg README.md", "README.md")
        worker.scripts = [shell[0], altered]
        control(
            "drop mobile world from publication",
            lambda: worker.run("publish", 2),
            "published bytes differ: world-mobile.svg",
        )
    drift = replace_once(
        chart, "Staged --> Failed: push refused", "Staged --> Published: push refused"
    )
    control(
        "chart reports a refused push as published",
        lambda: compare_chart(drift, edges),
        "chart/model edges differ",
    )
