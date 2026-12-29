---
name: verify
description: Render a profile example, inspect a release and verify the current GitHub landing page.
---

Use Python 3.11 or later and Git. Run `bin/profile-agent features`, then
`bin/profile-agent feature refresh` or `bin/profile-agent feature community`.
`bin/profile-agent schema` lists the formal suites and negative controls.

Render the fixed example with `bin/profile-agent preview OUT` in a new
external directory. Run `bin/profile-agent check-example OUT`. For an export
of the generated branch, use `bin/profile-agent inspect RELEASE` to check
the dated records and artwork. Keep examples separate from release checks.

From a clean standalone checkout, run
`bin/profile-agent verify --base BASE --output PROOF` with the protected
base commit and a fresh external proof directory. For an approved baseline
upgrade pass `--template-tree TREE`. Read the report and logs. See the
[engineering guide](../../../docs/engineering.md) for guard provenance.
