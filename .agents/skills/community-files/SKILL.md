---
name: community-files
description: Check the public paths from the organisation profile and repository README to each shared community policy.
---

# Public community files

`bin/profile-agent suite community-files` enumerates both entry pages and
all three policy destinations. The check reads the tracked link targets and
policy files. In a scratch copy it replaces each of the six links in turn.
Each change must fail at its actual entry page and missing destination.

The sources are `README.md`, `profile/README.md` and
`profile/checks/community_files.py`. Update the source bindings after
rechecking changed routes. The [journey](../verify/features/community.md)
describes the live readback. The protected template guard checks the content
of shared policies. GitHub controls repository-level inheritance.
