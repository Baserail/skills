# MCP tool ↔ brctl command map

The MCP server exposes API operations as tools (filtered by the token's
scopes); `brctl` exposes the same API as commands. Prefer whichever
interface the environment already has — permissions and audit logging
("via MCP") apply either way. Full command help: `brctl --help`,
`brctl db <command> --help`, and <https://baserail.dev/docs/cli>.

| MCP tool | brctl | Notes |
| --- | --- | --- |
| `listTeams` / `getTeam` | `brctl teams` | — |
| `listDatabases` / `getDatabase` | `brctl db list` / `db show NAME` | by name or id |
| `createDatabase` | `brctl db create NAME --plan … --allow …` | `--wait` prints the connection string |
| `describeSchema` | `brctl db schema NAME` | `--json` adds columns/indexes |
| `getDatabaseHealth` | `brctl db health NAME` | indexes, vacuum, wraparound |
| `runReadOnlySQL` | `brctl db sql NAME "SQL" [--limit N]` | `baserail_agent`, read-only |
| `explainQuery` | `brctl db explain NAME "SQL" [--analyze]` | — |
| `getInsights` / `getInsightsHistory` | `brctl db insights[-history] NAME` | `--range`, `--order`, `--limit` |
| `getQueryRegressions` / `getWaits` / `listSlowPlans` | `brctl db insights-regressions/-waits/-plans NAME` | — |
| `getQueryHistory` / plans | `brctl db insights-query[-plans] NAME QUERY-ID` | — |
| `databaseLogs` | `brctl db logs NAME` | `--since`, `--problems`, `--slow`, `--search` |
| `getMetrics` | `brctl db metrics NAME` | `--range` |
| `listSavedQueries` / `createSavedQuery` / delete/update | `brctl db queries` / `query` / `save-query` / `forget-query` | create is approval-gated via MCP |
| `proposeChange` | `brctl db propose NAME "SQL" [--file F] [--wait]` | tried on a copy first |
| `listProposals` / `getProposal` | `brctl db proposals NAME` / `db proposal NAME ID` | team-wide: `listTeamProposals` (MCP only) |
| `rejectProposal` | `brctl db reject-proposal NAME ID` | approval itself is console-only |
| `listBackups` / `backupNow` | `brctl db backups NAME` / `db backup-now NAME` | — |
| `listRestoreProofs` / `testRestore` | `brctl db restore-proofs NAME` / `db test-restore NAME` | drills |
| `restoreDatabase` (copy) | `brctl db copy NAME NEW …` | incl. `--from-copy` |
| previews (`list/get/create/deletePreview`) | `brctl db preview list/create/url/delete` | see the baserail-previews skill |
| `setAllowList` | `brctl db allow NAME --add/--remove IP` | IP rotation: check `getMyIP` first |
| `resizeDatabase`, sleep/wake, expiry, standby, replicas, disk, extensions, users | `brctl db resize/sleep/wake/expire/standby/replicas/disk/extension(s)/users` | destructive ones ask first |
| `listRegions` / `listPostgresVersions` | `brctl regions` / `brctl db versions` | — |
| `getPendingAction` | `brctl approvals show ID` | approve/reject happen in the console |
| `listBuckets` / bucket ops | `brctl bucket …` | uploads/keys are CLI-only by design |
| `createSandbox` / `runSandboxSQL` | `brctl sandbox` (+ `sandbox list/url/delete/keep`) | throwaway, 72h; sandbox SQL via MCP only |

Never exposed via MCP (by design): connection strings/passwords,
bucket secrets, API-token management, billing payments,
approve/reject of pending actions or proposals, and Ask actions.
Use `brctl` (locally) or the console for those.
