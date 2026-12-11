---
name: snapshot-publication
description: Compare the public refresh statechart with workflow execution and generated Git history.
---

# Snapshot publication

Run `bin/profile-agent suite snapshot-publication` from the published checkout. The direct command is `python3 -B profile/checks/formal.py --owner snapshot-publication`. The suite needs Python 3, Git, Bash and a writable temporary directory.

The [public refresh chart](chart.mmd) starts with receipt of an aggregate. Its executable model enumerates seven outcomes from each of four entry states. The suite compares the complete labeled graph with transitions observed from the checked-in workflow. The generator uses a deterministic clock and a local GraphQL fixture. The publication shell runs unchanged against fresh local clones and a disposable bare remote.

Readback checks all nine remote payload names and byte digests, the generated commit's parent, and the authored main ref. Replays cover first publication, identical bytes, invalid aggregate, inventory drift, renderer rejection, each single missing file, refused push and successful retry. Every chart edge must be observed. Three controls predict a commit for identical bytes in the model, drop the mobile world from the real shell command, and relabel a refused push as success in the chart. Each must produce its specific runtime or graph disagreement.

[Source bindings](source.sha256) include the real workflow, product scripts, model, chart, fixture and checks. After changing a source, review its transitions or postconditions and update its digest. Authentication, hosted runner scheduling and GitHub's live workflow interpretation require separate evidence. The private aggregate producer is upstream of this public chart.
