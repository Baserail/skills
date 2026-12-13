# MCP tool ↔ brctl command map

The MCP server exposes API operations as tools (filtered by the token's
scopes); `brctl` exposes the same API as commands. Prefer whichever
interface the environment already has — permissions and audit logging
("via MCP") apply either way. Full command help: `brctl --help`,
`brctl db <command> --help`, and <https://baserail.dev/docs/cli>.

Project, environment and deployment commands are in `brctl` 0.2.0 and
later; on an older brctl those rows mean MCP or the console. `brctl`
takes names and works in the project and environment saved by
`brctl project use` / `brctl env use` (or `--project` / `--environment`).

| MCP tool | brctl | Notes |
| --- | --- | --- |
| `listTeams` / `getTeam` | `brctl teams` | — |
| `listProjects` / `getProject` / `createProject` / `updateProject` / `deleteProject` | `brctl project list/show/create/spend-cap/delete`, `brctl project use NAME` | a project groups a team's deployments; `createDatabase` needs a `projectId` |
| `listEnvironments` / `getEnvironment` / `createEnvironment` / `cloneEnvironment` / `updateEnvironment` / `deleteEnvironment` / `provisionEnvironment` | `brctl env list/create/clone/rename/delete/retry`, `brctl env use NAME` | create/clone can provision the environment's database (fresh or branched) and/or bucket |
| `diffEnvironments` / `promoteEnvironment` | `brctl env diff A B` / `brctl env promote A B [--dry-run]` | secrets compared, never shown |
| `getProjectEnv` / `updateProjectEnv` / `getEnvironmentEnv` / `updateEnvironmentEnv` | `brctl project vars` / `brctl env vars` (`list`, `set K=V`, `unset K`) | env layers project < environment < deployment; scoped writes replace the layer's whole set (brctl merges for you), secrets masked |
| `listDeployments` / `getDeployment` / `createDeployment` / `updateDeployment` / `deleteDeployment` | `brctl deploy list/show/create/update/delete` (`--internal`, `--var K=V`) | types `web`/`static`/`worker`/`mcp`; custom CPU/memory resources are all four fields or none |
| `setDeploymentAutoscaling` / `listDeploymentScaleEvents` | `brctl deploy autoscale NAME --min N --max N [--cpu 70] [--memory 80]` (or `--off`) / `brctl deploy scale-events NAME` | brctl 0.3.0+; same price per copy; at most 10 copies and 4 GiB in all |
| `setDeploymentEdge` / `purgeDeploymentCache` | — (console or MCP) | cache `off`/`standard`/`everything`, firewall `off`/`detect`/`block` |
| `listDeploymentCode` / `searchDeploymentCode` / `getDeploymentCodeFile` / `openDeploymentFixPR` | — (console or MCP) | needs code access on; fix PRs go on a new branch |
| `restartDeployment` / `rollbackDeployment` | `brctl deploy restart NAME` / `brctl deploy rollback NAME [--build ID]` | — |
| `listBuilds` / `getBuild` / `createBuild` | `brctl deploy builds NAME` / `brctl deploy build NAME --repo URL [--wait]` | build from Git; without `deploymentId` a `deployment` spec is required and starts imageless |
| `getDeploymentLogTail` / `getBuildLogTail` | `brctl deploy logs NAME` / `brctl deploy build-logs NAME BUILD` | recent lines; the live SSE streams aren't tools |
| `createDeploymentLink` / `listDeploymentLinks` / `deleteLink` | `brctl deploy link NAME --database DB` / `deploy links` / `deploy unlink` | variables that stay current; `createEnvironmentLink` (MCP) links a whole environment |
| `listDeploymentDomains` / `addDeploymentDomain` / `retryDeploymentDomain` / `removeDeploymentDomain` | `brctl deploy domains/domain-add/domain-check/domain-remove NAME DOMAIN` | the answer names the CNAME and TXT records to create |
| `listTeamDomains` | `brctl domains` | every custom domain in the team |
| `createPreviewEnvironment` / `deletePreviewEnvironment` | `brctl env preview-up DEPLOYMENT --pr N --branch B` / `env preview-down` | from CI other than the GitHub webhook |
| `observeLogs` | `brctl logs [--since 1h] [--source S] [--problems]` | databases, deployments and builds in one list |
| `observeLogPatterns` / `observeTraceStats` | — (console or MCP) | log lines grouped by wording; per-operation counts, failures, p50/p95/p99 |
| `observeTraces` / `observeTrace` | `brctl traces` / `brctl trace ID` | OTLP traces |
| `listUptimeMonitors` / `createUptimeMonitor` / `updateUptimeMonitor` | `brctl uptime list/create/update [--accept success\|responding\|exact]` | `responding`: any answer below 500 counts as up |
| `listDatabases` / `getDatabase` | `brctl db list` / `db show NAME` | by name or id |
| `createDatabase` | `brctl db create NAME --plan … --allow …` | `--wait` prints the connection string; needs a `projectId` via MCP |
| `describeSchema` | `brctl db schema NAME` | `--json` adds columns/indexes |
| `getHealth` | `brctl db health NAME` | indexes, vacuum, wraparound |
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
| `getMaintenanceWindow` / `setMaintenanceWindow` / `listUpcomingMaintenance` | `brctl db maintenance-window NAME [set --day D --hour H]` / `brctl db maintenance NAME` | hour in the region's time zone |
| `listTeamAlerts` | — (console or MCP) | an alert's `investigation` is Dispatch's write-up, when the team has it on |
| `listRestoreProofs` / `testRestore` | `brctl db restore-proofs NAME` / `db test-restore NAME` | drills |
| `restoreDatabase` (copy) | `brctl db copy NAME NEW …` | incl. `--from-copy` |
| preview databases (`list/get/create/deletePreview`) | `brctl db preview list/create/url/delete` | see the baserail-previews skill; PR preview *environments* are the deployments above, made by the GitHub App webhook |
| `setAllowList` | `brctl db allow NAME --add/--remove IP` | IP rotation: check `getMyIP` first |
| `resizeDatabase`, sleep/wake, expiry, standby, replicas, disk, extensions, users | `brctl db resize/sleep/wake/expire/standby/replicas/disk/extension(s)/users` | destructive ones ask first |
| `listRegions` / `listPostgresVersions` | `brctl regions` / `brctl db versions` | — |
| `getPendingAction` | `brctl approvals show ID` | approve/reject happen in the console |
| `listBuckets` / bucket ops | `brctl bucket …` | uploads/keys are CLI-only by design |
| `createSite` / `rebuildSite` / `listSiteBuilds` | `brctl site create NAME --repo URL [--branch B]` / `site rebuild NAME` / `site builds NAME` | a website built from a GitHub repository into a bucket; pushes rebuild it; brctl with site support (Baserail/cli#5) |
| `createSandbox` / `runSandboxSQL` | `brctl sandbox` (+ `sandbox list/url/delete/keep`) | throwaway, 72h; sandbox SQL via MCP only |

Never exposed via MCP (by design): connection strings/passwords,
bucket secrets, API-token management,
approve/reject of pending actions or proposals, Dispatch (questions,
threads, its actions, turning alert investigations on and continuing one) and the team's own model keys, GitHub App
linkage (claim/unlink is a signed-in console settings action), and the
streaming deployment/build log feeds (`deploymentLogs`/`buildLogs` are
SSE endpoints — follow status via `getDeployment`/`getBuild` and open
the console for live logs).
Use `brctl` (locally) or the console for those; Dispatch, model keys and
GitHub linkage are console-only (no token reaches them). Billing is
console-only for agents: there are no billing MCP tools, and although
`brctl` has `billing`, `prices` and `topup` commands for a person at a
terminal, an agent shouldn't run them (a top-up moves money). Send the
user to the console for anything billing. `brctl currencies` (no sign-in)
only lists each currency's smallest and largest top-up.
