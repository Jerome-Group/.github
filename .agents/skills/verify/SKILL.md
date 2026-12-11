---
name: verify
description: Drive the public organisation profile, inspect its rendered snapshot and verify shared policy routes or refresh changes.
---

# Verify the public profile

Run `bin/profile-agent features` and load `bin/profile-agent feature refresh`
or `bin/profile-agent feature community`. `bin/profile-agent schema` lists the
subsystem skills. Use Python 3.11 or newer, Git and Bash.

From a clean public checkout, point `OUT` to a new directory on the operator's
verification volume. `bin/profile-agent preview "$OUT"` runs the dashboard
renderer with one synthetic issue and a seven-line Python aggregate. Inspect
the nine files with `bin/profile-agent inspect "$OUT"`. The preview uses
local inputs and performs no GitHub write. Remove only your preview after
retaining its output inventory and any evidence you need.

Run `bin/profile-agent community` to follow the public policy routes. Run
`bin/profile-agent suite OWNER` for a subsystem's properties, controls and
runtime bounds. For delivery, use `bin/profile-agent verify --base "$BASE"
--output "$PROOF"` with the exact protected public commit and a new external
proof directory. Review report.json and each recorded log. During an approved
starter migration, pass the independently reviewed tree with `--template-tree`.
The [engineering guide](../../../docs/engineering.md) explains how to run the
same integrity guard directly from protected code.

The private publisher reviews the authored tree in its own protected PR.
After publication, compare public main with the reviewed tree and check
the generated ref captured in the plan. The [refresh journey](features/refresh.md)
identifies the live evidence for the scheduled service.
