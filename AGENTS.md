# Player-facing release notes

For player-visible changes, add a short Spanish entry to the beginning of
`player-release-journal.json` with a new stable ID and kind `new`, `improvement`,
or `fix`. Keep the newest 12 entries; never edit or reuse an existing ID.
Do not include commit messages, internal infrastructure, credentials or user data.
For changes without player-facing impact, put `Player-notes: none` on its own
line in the PR description. The journal is informational; production packaging
and deployment stay unchanged. Infra stamps the exact staging source SHA.
