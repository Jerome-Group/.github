# Public profile refresh

The daily private workflow counts the default branches of every organisation
repository. It dispatches language totals and the repository count to the
public workflow. Private names, revisions and files stay with the private
collector. The public workflow adds public activity, generates nine payloads
and publishes them together on `profile-data`.

```mermaid
stateDiagram-v2
    [*] --> Collecting
    Collecting --> Failed: inventory changed or collector rejects data
    Collecting --> Downloading: stable public inventory
    Downloading --> Failed: archive failure or invalid aggregate
    Downloading --> Rendering: aggregate covers the organisation
    Rendering --> Failed: render fails
    Rendering --> Checking: files rendered
    Checking --> Failed: a required output is missing
    Checking --> Staged: all nine files copied
    Staged --> Failed: GitHub push fails
    Staged --> Published: complete tree pushed
    Failed --> Collecting: retry, previous tree intact
    Published --> Collecting: next refresh
```

A collection or publication failure leaves the previous snapshot available.
The bounded model checks that each published snapshot uses public activity,
a complete aggregate and all nine files. GitHub API accuracy, the runner's
schedule and image rendering are observed independently.

[Public refresh runs](https://github.com/Jerome-Group/.github/actions/workflows/profile.yml) ·
[Latest snapshot](https://github.com/Jerome-Group/.github/tree/profile-data)
