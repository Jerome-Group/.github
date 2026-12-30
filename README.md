# `.github`

The Jerome Group organisation's public profile and default community health files. GitHub serves the health files here to **every**
repository the organisation owns that has not committed its own copy of a given file — private
repositories included; only this repository has to be public for that to work.

| Path | Where it shows up |
|------|-------------------|
| `profile/README.md` | The organisation's page at <https://github.com/Jerome-Group> |
| [Contributing](CONTRIBUTING.md), [Code of Conduct](CODE_OF_CONDUCT.md), [Security](SECURITY.md) | Every repository lacking its own copy |
| `.github/ISSUE_TEMPLATE/` | The issue forms of every repository with no `ISSUE_TEMPLATE` folder of its own |

Read the [local instructions](AGENTS.md) for the profile and its publication procedure.

Overriding is per file, with one exception: a repository that has *any* `.github/ISSUE_TEMPLATE`
folder of its own inherits **none** of the forms here, not even the ones it did not replace.

## Editing this

**Do not edit these files here.** They are applied from the organisation's private management
hub, where they are reviewed, and an edit made in this repository is reverted by the next apply
rather than kept. Propose changes in the management repository.

Our [Code of Conduct](CODE_OF_CONDUCT.md) uses the [Contributor Covenant](https://www.contributor-covenant.org)
v2.1 with the organisation enforcement contact. A project may add local
instructions in its designated section. Each project chooses its own license.

Both profiles list every qualifying repository with its stars and merged
PRs. Each number opens its PR directly.

## Verify the public profile

Use `bin/profile-agent features` to find the [verification guide](.agents/skills/verify/SKILL.md)
and the [refresh procedure](profile/lifecycle.md). The personal and organisation
pages read the same [published record](https://github.com/Jerome-Group/.github/tree/profile-data).
