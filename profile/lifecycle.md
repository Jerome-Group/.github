# Profile refresh

The two GitHub pages share one edition. A private job runs on a 15-minute schedule. It counts both
owners’ current public and private non-fork default branches and merges by
all authors. Only aggregate counts, the four public projects and qualifying
public upstream contributions reach the record. The latest six UTC calendar
months include the current partial month.

Each run discovers new and removed repositories and refreshes upstream
stars and PRs. It reuses unchanged counts between daily recounts. When the
data and artwork have not changed, a match on all four live refs skips
publication. UTC and SGT identify the last published observation.

The job checks all four previous refs. It updates the personal
`profile-data` mirror, publishes the organisation `profile-data` and its
generated README together, and updates the personal generated README last.
It advances each default branch only when the README changes. Retry an
interrupted update to reconcile the refs, then compare both manifest hashes
and both default READMEs with `auto.md`.

GitHub stores native links in the generated Markdown. The upper controls
open the latest automatic, light, dark and text editions. Both default
pages pair the four projects and the charts in two columns. The illustrated
contributions heading shows the total. The rows below show full repository
names, merge counts, stars and a direct link for each merged PR.
Both read the organisation’s `profile-data` images. A failed final push can
leave the personal README on its previous links until a retry completes.
