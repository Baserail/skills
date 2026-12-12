---
name: baserail-previews
description: Baserail has two different PR previews — preview databases (per-pull-request PostgreSQL copies via the previews API, brctl db preview, or the Baserail GitHub Action, for CI tests and migrations) and PR preview environments (ephemeral environments running a deployment built from the PR head, auto-created on PR open when a deployment tracks the repo, commented on the PR, torn down on close). Use when setting up either, telling them apart, testing a schema change on a copy, or troubleshooting preview creation, credentials, scopes, expiry or cleanup.
license: MIT
compatibility: Requires a Baserail API token (for CI/brctl) or MCP connection with the change/data scopes as noted, and source-database access. Preview copies are real databases billed per plan while awake; they expire and sleep automatically.
---

# Baserail previews: databases vs environments

"PR preview" means two different things here — establish which one the
user means before doing anything:

| | **Preview database** | **PR preview environment** |
| --- | --- | --- |
| What it is | A copy of one source database (restored from its latest backup, replayed to the most recent archived change), keyed per pull request | An ephemeral **environment** in a project, with a **deployment** built from the PR's head branch (+ the database/bucket it provisions) |
| Created by | You / CI calling the previews API (below) | The GitHub App webhook, automatically on PR open |
| Gives you | A `DATABASE_URL` to run tests/migrations against | A running app at its deployment address, e.g. `shop-api-feat-thing.ng-abj-1.baserail.app` |
| Credentials | The preview's connection string, fetched from the *source* (below) | The deployment's layered env vars; secrets are never shown via MCP |
| Cleanup | `deletePreview`, Action `mode: delete`, or auto-expiry/sleep | PR closed tears it down; the source deployment is never touched |

A preview environment's own database (when one is provisioned, branched
from production's) is linked from the environment record — it is *not* a
previews-API copy keyed `pr-N`, and has no preview-credentials endpoint.
Conversely, a preview database runs no app code. The rest of this skill
keeps the two apart section by section.

## PR preview environments (deployments)

How one comes to exist, end to end:

1. **Prerequisites.** The Baserail GitHub App is installed and that
   installation is **claimed by the team** — claiming/unlinking is a
   console settings action done by a signed-in person, not an MCP tool;
   an agent cannot link it for them. And a (non-preview) deployment in
   the claiming team already tracks the PR's repo — normally a
   deployment created with `createBuild` from that repo.
2. **On PR opened** (also `reopened`), Baserail creates/reuses the
   preview environment (`pr-<number>` slug, named from the PR/branch),
   copies the source deployment's spec (and its deployment-scope env)
   into a preview deployment in it, copies env vars from the project's
   production environment (else the source deployment's environment),
   attempts a bucket and a database branched from production's (else
   the source environment's), and queues a build of the PR head branch
   (always the repo's `Dockerfile`).
3. **It comments on the PR** — one marked Baserail comment, updated as
   the build progresses, carrying the deployment's address once it is
   up. If *no* deployment tracks the repo, that comment instead says to
   create a deployment from the repo first (console: New deployment →
   Build from Git), then close/reopen the PR — no environment is made.
4. **On `synchronize`** (new pushes) the same environment/deployment is
   reused and a build of the new head is queued. A push to the PR branch
   does not also go through push-to-deploy — previews own that build.
5. **On PR closed**, teardown deletes the preview deployment and
   environment and the database/bucket the preview itself provisioned.
   The source deployment, its environment, database and bucket are
   never touched.

An agent's job here is mostly to *observe and explain*, not to drive it
by hand: `listEnvironments`/`getEnvironment` (a preview environment
carries a `preview` field — PR number, URL, branch, status),
`listDeployments`/`getDeployment` and `listBuilds`/`getBuild` in that
project, following the linked PR from the environment's `preview.url`.
Don't create, clone or delete lookalike environments to simulate a
preview, and don't hand-drive a preview deployment's lifecycle — the
webhook owns it; a stuck preview is fixed by fixing its build
(`getBuild` error) or by closing/reopening the PR, not by poking the
environment. Only clean one up by hand (`deleteDeployment` /
`deleteEnvironment`) if the user explicitly asks you to remove a stuck
preview whose PR is already closed.

**From a CI other than GitHub's webhook** (GitLab, Buildkite, a script),
the same preview environment can be made and removed on purpose:
`createPreviewEnvironment(team, projectId, {deploymentId, prNumber,
branch, repoUrl?, headSha?, prUrl?})` and `deletePreviewEnvironment`, or
`brctl env preview-up DEPLOYMENT --pr N --branch B` and
`brctl env preview-down DEPLOYMENT --pr N` (brctl 0.2.0 and later), or
the GitHub Action's `target: environment` mode. Calling it again for the
same pull request reuses the environment and builds the new head.

## Preview databases: lifecycle

A preview database is the safe place to test schema changes and
migrations before they ever touch the real database: changes on the
preview never affect the source, and vice versa. It is *not* created by
the PR-preview-environment webhook above, and creating one runs no app
code.

```text
create (idempotent per key) → provisioning (~1-2 min) → ready
  → run tests against its DATABASE_URL → delete on PR close
  (or auto-expire / auto-sleep; either way it falls into Recently
   deleted, restorable for 30 days)
```

Create/get (same preview for the same key, pushes expiry back):

- MCP: `createPreview(sourceId, key="pr-142", {prNumber, repo, branch, commit, expiresInHours, allowCaller})`
  — a change tool: via MCP it waits for a person's approval.
- CLI: `brctl db preview create NAME [KEY] [--pr N] [--expires 3d] [--allow-runner] [--wait]`
- GitHub Action: `uses: Baserail/github-action@v1` (below).

Then: `getPreview` / `brctl db preview list NAME` to watch status,
`describeSchema` + a row count to confirm it's the copy you expect.
`--wait` / polling until `ready` (provisioning first takes ~90s on dev).

## Preview databases: GitHub Action

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    env:
      DATABASE_URL: ${{ steps.preview.outputs.database-url }}
    steps:
      - uses: actions/checkout@v4
      - uses: Baserail/github-action@v1
        id: preview
        with:
          api-token: ${{ secrets.BASERAIL_API_TOKEN }}
          database-id: ${{ vars.BASERAIL_DATABASE_ID }}
          expires-hours: '72'
      - run: npm ci && npm test   # hits the preview, never the source

  cleanup:  # separate job, if: github.event.action == 'closed'
    # same uses: with mode: delete
```

Guard creation to same-repo branches
(`github.event.pull_request.head.repo.full_name == github.repository`) —
fork PRs get no secrets, and strangers shouldn't spin up databases.

## Preview database credentials (the subtle part)

The create response carries no password. Fetch the preview's
connection string through the **source** preview endpoint:

- `brctl db preview url NAME [KEY] [--wait]` — polls until ready, then prints it
- REST: `GET /api/v1/databases/{source-id}/previews/{key}/credentials`
- The Action does this for you (polling while provisioning) and exposes
  it as the masked `database-url` output.

Do **not** use `GET /databases/{preview-id}/credentials` with a
source-scoped token — it 403s ("limited to particular databases").
Required token scopes: `change` (create and delete), `data`
(credentials). A preview key is lowercase letters/digits/hyphens,
≤20 chars (`pr-142` by convention; the Action/brctl derive it from the
PR event).

## Verify preview-database isolation before trusting it

1. Count rows / describe schema on source and preview — they start equal.
2. Run your change/test writes **only** against the preview's
   connection string (`DATABASE_URL` env in CI).
3. Re-check the source is unchanged (counts/schema). If both changed,
   your test hit the wrong database — stop and fix the wiring.
4. For schema changes, the proposal flow (`proposeChange` /
   `brctl db propose`) on the *source* is the production path; a
   preview is for trying migrations/app code end-to-end first.

## Preview database cleanup

- `deletePreview` / `brctl db preview delete NAME [KEY]` /
  Action `mode: delete` — fine if it's already gone (404 tolerated).
- Otherwise it auto-expires (`expiresInHours`, default 7 days; each
  create call pushes it back) and auto-sleeps after idle minutes
  (default 30). Deleted previews are restorable from Recently deleted
  for 30 days (`restoreDeletedDatabase` / `brctl db restore-deleted`).

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| 401 token isn't valid | Revoked/expired/mistyped token in the secret | New token (Account → API tokens, CI kind); update the secret |
| 403 doesn't have the change scope | Token lacks essentials for create | Recreate token with `change` (delete included) + `data` for credentials |
| 403 limited to particular databases | Fetched credentials by preview id with a source-only token | Use the source preview-credentials endpoint (`brctl db preview url`) |
| 403 doesn't have the data scope | Credentials fetch without `data` | Add `data` scope to the token |
| Stuck `provisioning` | Copy restore still running (~1-2 min typical) | Poll `getPreview`/`db preview list`; `--wait` handles this |
| Preview credentials empty but create OK | Credentials fetched before ready, or scope above | App polls; check the run's warning line for the HTTP detail |
| Fork PRs fail (preview database) | Secrets aren't available to forks (by design) | Skip preview creation for forks; preview only same-repo branches |
| No PR preview environment on the PR | No deployment tracks this repo, or the GitHub App installation isn't claimed by the team | Read the Baserail comment on the PR; create a deployment from the repo (`createBuild`/console), have a person claim the installation in console settings, then close/reopen the PR |
| PR preview environment stuck `provisioning` | Its head-branch build is queued/building, or failed | Poll `getBuild` for the preview deployment and read its `error`; the PR comment tracks the same build |
| Confusing a preview database for a preview environment (or vice versa) | Same "PR preview" name, different machinery | Preview database = DB copy + `DATABASE_URL` for tests (this skill, lower half); preview environment = deployment in an ephemeral environment at a `*.ng-abj-1.baserail.app` address (upper half) |
