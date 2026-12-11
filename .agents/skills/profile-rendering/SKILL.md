---
name: profile-rendering
description: Check aggregate privacy, public activity totals and safe text across the nine profile payloads.
---

# Profile rendering

Run `bin/profile-agent suite profile-rendering` from the published checkout. The direct command is `python3 -B profile/checks/formal.py --owner profile-rendering`.

Seventeen aggregate inputs exercise required fields, aggregate-only rows, integer counts and per-language sums. The production renderer receives empty and populated synthetic collections with an excluded record. The oracle compares the public repository set, assisted-PR count, linked resolutions and language totals. It checks the Markdown title, all seven SVG documents, and linked text in both the 900- and 480-pixel worlds. Both renders must produce precisely nine payloads.

Two source mutations admit unexpected aggregate fields and omit HTML escaping from Markdown titles. Each must fail its named property for the suite to pass. The fixed clock and input strings make these offline data and markup checks reproducible. Display geometry and browser font rendering require separate visual checks.

[Source bindings](source.sha256) cover the production renderer, collector, assistance classifier, world and checks. Update the relevant digest after reviewing changes and replaying the contract.
