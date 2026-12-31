---
name: profile-rendering
description: Replay theme selection and direct GitHub links over full and partial rows.
---

Run `bin/profile-agent suite profile-rendering`. Compare the [chart](chart.mmd)
with the trace across empty, partial, full and repeated contribution rows
in each mode. Mutation cases must reject a stale link, an unfilled row, a
missing caption, an invalid phone width, a disclosure wrapper, a linked heading and uneven overview
columns, then recover on regeneration. Verify the current default README by regenerating it
from its pull-request links. Reject anchor and caption disagreement. Check
actual layout on GitHub separately. Rebind reviewed generator changes after
replaying the suite.
