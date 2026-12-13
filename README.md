# Baserail skills for AI coding assistants

[Agent Skills](https://agentskills.io) that teach AI assistants (Claude
Code, OpenCode, Codex, Cursor and other skills-compatible clients) to use
[Baserail](https://baserail.dev) — projects and environments that deploy
apps (by container image or build from Git, including PR preview
environments), managed PostgreSQL, and object storage — safely: through
the Baserail MCP server or the `brctl` CLI, with human approval gates
for anything that changes a real database or deployment.

## You stay in charge

The skills grant nothing. What an assistant can do is set by the token
you approved, under **Account → API tokens**:

- **Permission mode**: `manual` (every change waits for you under
  Approvals; where a client connected by signing in starts),
  `accept_edits` (destructive changes wait), `auto` (deletes and access
  changes wait) or `bypass` (nothing waits; proposed SQL still does).
- **Scopes**: look only, run read-only SQL, or ask for changes, never
  more than your own role.
- **Where it reaches**: one project, one environment, or particular
  databases.

An assistant can never approve its own request, and everything it asks
for is in your team's activity log.

## Install

With the [skills.sh](https://skills.sh) installer (auto-detects your
agents):

```bash
npx skills add Baserail/skills
```

Or by hand — copy a skill directory into your agent's skills folder:

| Agent | User skills directory | Project skills directory |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| Other skills-compatible agents | your agent's skills directory | your agent's project skills directory |

## Skills in this repo

| Skill | What it covers |
| --- | --- |
| [`baserail`](skills/baserail/SKILL.md) | Core workflow: connect (MCP or brctl), then team → project → environment → deployment (by image or Git build; `web`/`static`/`worker`/`mcp`, custom resources, layered env vars, autoscaling, edge cache and firewall), reading code and opening fix PRs, log patterns, trace stats and alert investigations, databases, read-only SQL, schema/health/insights/logs/metrics, backups, restore drills & maintenance windows, schema-change proposals (tried on a copy, approved by a person), buckets and static websites built from Git, token scopes and safety rules. Includes a [tool↔command map](skills/baserail/references/cli-commands.md). |
| [`baserail-previews`](skills/baserail-previews/SKILL.md) | The two PR previews, kept apart: preview *databases* (per-PR PostgreSQL copies: idempotent create by key, ready polling, preview credentials the right way, GitHub Actions setup with [`Baserail/github-action`](https://github.com/Baserail/github-action), isolation checks, expiry/sleep/cleanup) and PR preview *environments* (deployments in ephemeral environments, auto-created on PR open when a deployment tracks the repo, commented on the PR, torn down on close). |

## Prerequisites

- Baserail MCP: add `https://mcp.baserail.dev` in your client (OAuth
  sign-in), or use `brctl mcp` over stdio after `brctl mcp login`.
- `brctl` (for terminal/CI work): `brew install baserail/tap/brctl`, or
  the install script from [Baserail/cli](https://github.com/Baserail/cli),
  signed in with an API token from **Account → API tokens**.

The skills only teach; they grant nothing. Tools and commands remain
filtered by your token's scopes and permission mode (see "You stay in
charge" above).

## Development

```bash
python3 scripts/validate_skills.py   # frontmatter + structure checks (CI runs this)
```

## License

MIT — see [LICENSE](LICENSE).
