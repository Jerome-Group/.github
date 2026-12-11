---
name: public-activity
description: Check public membership, GraphQL pagination and a stable repository inventory.
---

# Public activity collection

Run `bin/profile-agent suite public-activity` from the published checkout. The direct command is `python3 -B profile/checks/formal.py --owner public-activity`.

The suite drives the production collector with synthetic GraphQL pages. Seven ownership, visibility and missing-repository cases exercise the membership model. Eleven complete traces cover two paged repositories, empty and reordered inventories, a stalled cursor, membership drift, and changes in visibility or ownership at each read boundary. The oracle checks exact issue and pull-request identities on success and the cause of each rejection.

Two controls change a copy of the collector in memory. Ignoring visibility must admit a rejected row. Reusing the first inventory must miss a repository change. The suite fails if either defect survives.

[Source bindings](source.sha256) cover the collector and executable checks. After changing a bound file, review the properties and refresh its digest in the manifest. The suite checks each digest and the exact input list before replay. The fixture covers API response handling. Live authentication and GitHub's current inventory require a separate readback.
