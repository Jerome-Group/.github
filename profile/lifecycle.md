# Public profile refresh

The daily private workflow counts the default branches of every organisation
repository. It dispatches language totals and the repository count to the
public workflow. Private names, revisions and files stay with the private
collector. The public workflow adds public activity, generates nine payloads
and publishes them together on `profile-data`.

The [public workflow statechart](../.agents/skills/snapshot-publication/chart.mmd)
starts when the public repository receives the aggregate. Run
`bin/profile-agent suite snapshot-publication` to replay its success,
failure and retry paths against an isolated Git remote.

A collection or publication failure leaves the previous snapshot available.
The bounded model checks that each published snapshot uses public activity,
a complete aggregate and all nine files. GitHub API accuracy, the runner's
schedule and image rendering are observed independently.

[Public refresh runs](https://github.com/Jerome-Group/.github/actions/workflows/profile.yml) ·
[Latest snapshot](https://github.com/Jerome-Group/.github/tree/profile-data)
