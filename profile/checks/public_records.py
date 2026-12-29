import datetime as dt
from itertools import product
import json
import layout
from records import encoded, text_view, validate, window
from release import articles

SOURCES = (
    "profile/records.py",
    "profile/layout.py",
    "profile/links.json",
    "profile/release.py",
)


def verify(root):
    observed = 0
    controls = set()
    for month, first, last, extra in product(range(1, 13), [0, 1], [0, 3], [0, 1]):
        now = dt.datetime(2027, month, 1, 17, 0, 0, tzinfo=dt.timezone.utc)
        bins = window(now)
        a, b = list(bins)[0], list(bins)[-1]
        bins[a], bins[b] = first, last
        total = first + last + extra
        value = layout.fixture()
        value.update(
            months=bins, as_of=now.strftime("%Y-%m-%dT%H:%M:%SZ"), merged=total
        )
        for p in value["projects"].values():
            p["merged"] = 0
        utc = now.strftime("%d %b %Y, %H:%M:%S UTC")
        sgt = (now + dt.timedelta(hours=8)).strftime("%d %b %Y, %H:%M:%S SGT")
        page = text_view(value)
        if utc not in page or sgt not in page or f"**{total:,} merged**" not in page:
            raise ValueError("Wrong observation")
        if articles(json.loads(encoded(value))) != articles(value):
            raise ValueError("Unstable record")
        for fault, change in (
            ("unknown-field", {"names": []}),
            (
                "incomplete-window",
                {"months": {k: v for k, v in bins.items() if k != a}},
            ),
            ("partial-total", {"code_lines": 10}),
            (
                "repeated-number",
                {"upstream": [dict(repo="other/test", stars=1, prs=[1, 1])]},
            ),
            (
                "owned-upstream",
                {"upstream": [dict(repo="Jerome-Group/test", stars=1, prs=[1])]},
            ),
            ("invalid-merge", {"merged": False}),
            ("future-bin", {"months": {**bins, b: total + 1}}),
        ):
            try:
                validate({**value, **change})
            except ValueError:
                controls.add(fault)
            else:
                raise ValueError("Negative control survived: " + fault)
        observed += 1
    print(
        json.dumps(
            dict(
                observations=observed,
                controls=sorted(controls),
                mutations=observed * len(controls),
            )
        )
    )
