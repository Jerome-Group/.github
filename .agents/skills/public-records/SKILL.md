---
name: public-records
description: Check the public projection, calendar, counts and deterministic text.
---

Run `bin/profile-agent suite public-records`. Inspect the twelve UTC
month boundaries, eight count combinations per month and seven rejected
mutations per record. The `incomplete-window` control deletes the oldest
month. Recompute the source binding only after reviewing drift and verifying
the suite. Public inputs cannot establish repository access or data freshness.
