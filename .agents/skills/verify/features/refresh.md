# Refresh the organisation profile

Open the organisation profile or the text edition in `profile/README.md`.
The public workflow accepts a source-count aggregate, collects public issues
and pull requests, renders the dashboard, then updates `profile-data`.

Run `bin/profile-agent preview "$OUT"` with a fresh path and inspect the
snapshot with `bin/profile-agent inspect "$OUT"`. Expect one synthetic issue
from `Jerome-Group/example`, seven Python lines, desktop and mobile world
SVGs, six other text or graphic outputs and snapshot.json. A missing payload
fails inspection. The prior preview directory is refused on a second call.

Run these public subsystem suites when their inputs change.

- `bin/profile-agent suite public-activity` checks public inventory and activity collection.
- `bin/profile-agent suite profile-rendering` checks rendered output and the aggregate boundary.
- `bin/profile-agent suite snapshot-publication` compares the refresh model with the workflow and an isolated Git remote.

See the [publication chart](../../snapshot-publication/chart.mmd) and
[lifecycle](../../../../profile/lifecycle.md) for rejection, retry and live
readback. The synthetic preview and temporary Git remote cover the local
pipeline. Check the real workflow result, branch and public profile for a
production refresh.
