---
name: baserail-previews
description: Create, use, verify and delete per-pull-request preview (branch) copies of a Baserail PostgreSQL database — via the Baserail GitHub Action (Baserail/github-action), brctl db preview, or MCP preview tools. Use when setting up PR preview databases in CI, testing a schema change on a copy first, or troubleshooting preview creation, credentials, scopes, expiry or cleanup.
license: MIT
compatibility: Requires a Baserail API token (for CI/brctl) or MCP connection with the change/manage/data scopes as noted, and source-database access. Preview copies are real databases billed per plan while awake; they expire and sleep automatically.
---

# Baserail preview databases

A preview is a copy of a source database (restored from its latest
backup, replayed to the most recent archived change), keyed per pull
request. It's the safe place to test schema changes and migrations
before they ever touch the real database: changes on the preview never
affect the source, and vice versa.

## Lifecycle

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

## GitHub Action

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

## Credentials (the subtle part)

The create response carries no password. Fetch the preview's
connection string through the **source** preview endpoint:

- `brctl db preview url NAME [KEY] [--wait]` — polls until ready, then prints it
- REST: `GET /api/v1/databases/{source-id}/previews/{key}/credentials`
- The Action does this for you (polling while provisioning) and exposes
  it as the masked `database-url` output.

Do **not** use `GET /databases/{preview-id}/credentials` with a
source-scoped token — it 403s ("limited to particular databases").
Required token scopes: `change` (create), `manage` (delete), `data`
(credentials). A preview key is lowercase letters/digits/hyphens,
≤20 chars (`pr-142` by convention; the Action/brctl derive it from the
PR event).

## Verify isolation before trusting it

1. Count rows / describe schema on source and preview — they start equal.
2. Run your change/test writes **only** against the preview's
   connection string (`DATABASE_URL` env in CI).
3. Re-check the source is unchanged (counts/schema). If both changed,
   your test hit the wrong database — stop and fix the wiring.
4. For schema changes, the proposal flow (`proposeChange` /
   `brctl db propose`) on the *source* is the production path; a
   preview is for trying migrations/app code end-to-end first.

## Cleanup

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
| 403 doesn't have the change scope | Token lacks essentials for create | Recreate token with `change` (+ `manage` to delete, `data` for credentials) |
| 403 limited to particular databases | Fetched credentials by preview id with a source-only token | Use the source preview-credentials endpoint (`brctl db preview url`) |
| 403 doesn't have the data scope | Credentials fetch without `data` | Add `data` scope to the token |
| Stuck `provisioning` | Copy restore still running (~1-2 min typical) | Poll `getPreview`/`db preview list`; `--wait` handles this |
| Preview credentials empty but create OK | Credentials fetched before ready, or scope above | App polls; check the run's warning line for the HTTP detail |
| Fork PRs fail | Secrets aren't available to forks (by design) | Skip preview creation for forks; preview only same-repo branches |
