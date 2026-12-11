"""Fixture clock and read-only call trace for the workflow's Python subprocess."""

import datetime
import json
import os
from pathlib import Path
import sys


def observe(frame, event, ignored):
    if event == "call":
        function = frame.f_code.co_name
        script = Path(frame.f_code.co_filename).name
        if (script, function) in {
            ("dashboard.py", "load_source_lines"),
            ("collect.py", "collect"),
            ("dashboard.py", "render_snapshot"),
        }:
            with open(os.environ["PROFILE_TRACE"], "a") as stream:
                print(json.dumps(function), file=stream)


if Path(sys.argv[0]).name == "dashboard.py":

    class FixtureClock(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            fixed = cls(2026, 1, 6, 12, tzinfo=datetime.timezone.utc)
            return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)

    datetime.datetime = FixtureClock
    sys.setprofile(observe)
