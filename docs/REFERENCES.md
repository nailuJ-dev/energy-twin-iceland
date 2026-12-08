# Source references — checked 2026-11-17

The links below inform the proposed agent formats, CI design and security constraints.
They do not imply that the Stage 3 stack or external tools were run.

- OpenAI, Codex agent/workflow guidance: https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex
- OpenAI, Skills for open-source maintenance / SKILL.md: https://developers.openai.com/blog/skills-agents-sdk
- Anthropic, Claude Code project instruction settings: https://code.claude.com/docs/en/settings
- Anthropic, Claude Code skills: https://code.claude.com/docs/en/skills
- Cursor, project rules metadata and auto attachment: https://docs.cursor.com/context/rules-for-ai
- GitHub Actions, workflow permissions: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- GitHub Actions, security recommendations: https://docs.github.com/en/actions/reference/security/secure-use
- Docker, Compose service security options: https://docs.docker.com/reference/compose-file/services/
- SQLite, WAL and network filesystem limitations: https://sqlite.org/wal.html
- Apache Software Foundation, Apache-2.0: https://www.apache.org/licenses/LICENSE-2.0

No scientific or data-licence claim is made from these developer references. Dataset
rights must be checked at the specific data-file level before distribution.

GitHub action tag lookup via GitHub API, 2026-11-17: `actions/checkout@v6` ->
`d23441a48e516b6c34aea4fa41551a30e30af803`; `actions/setup-python@v6` ->
`ece7cb06caefa5fff74198d8649806c4678c61a1`. Pinned SHA prevents a later tag
change from silently modifying this build; revisions still need regular CVE review.
