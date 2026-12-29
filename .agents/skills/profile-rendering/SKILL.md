---
name: profile-rendering
description: Replay theme selection and direct GitHub links over full and partial rows.
---

Run `bin/profile-agent suite profile-rendering`. Compare the [chart](chart.mmd)
with the trace for one through seven contributions in each mode. Each case
must reject a stale link, a shortened row and a missing caption, then
recover on regeneration. Verify the current default README by regenerating it
from its pull-request links. Reject anchor and caption disagreement. Check
actual layout on GitHub separately. Rebind reviewed generator changes after
replaying the suite.
