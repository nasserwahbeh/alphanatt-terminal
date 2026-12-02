# Architecture

Three processes and one Postgres.

| Process         | Runs                                | Reads                       | Writes   |
| --------------- | ----------------------------------- | --------------------------- | -------- |
| `market-worker` | `services/market/node`, `worker.js` | public venue APIs, `market` | `market` |
| `market-api`    | `services/market/node`, `api.js`    | `market`                    | nothing  |
| `web`           | `services/web`                      | market API, `auth`          | `auth`   |

Only `web` is public. The API and Postgres are reached over the private network.

## Data flow

1. The worker polls each venue on its own schedule. A response is parsed with Zod, then upserted.
2. Expensive models are recomputed from stored rows and saved as documents. Cheap ones are computed when asked for.
3. The API answers from Postgres and tags responses with an `ETag` and a short `Cache-Control`.
4. A web loader calls the API through the generated SDK and renders HTML on the server.
5. In the browser, the market list and the last candles refresh through same-origin routes under `/api`. The browser never talks to the market API or a venue.

## Failure

- A venue goes down: its job records the error in `market.sync_state` and the last stored reading stays.
- The worker goes down: pages keep rendering, and `updatedAt` is when their source was last synced.
- The API goes down: pages that need it show a retry screen. Sign-in, legal pages and the script library still work.
- Two workers run at once: advisory locks let one of them do each job.

## Contract

`services/market/node/src/contract` defines every request and response. `pnpm sdk:gen` writes `services/market/sdk/openapi.json` and the TypeScript types from it. CI fails when they are out of date, and a breaking change fails the website's type check.

## Accounts

`better-auth` with email and password, Google and GitHub. Sessions, accounts and rate limits are rows in the schema `auth`. Nothing on the site requires an account.

`import-legacy-accounts` copies users from the previous database once, when `ALN_LEGACY_DATABASE_URL` is set. It records completion so deleted accounts stay deleted.

## Deployment

`.railway/railway.ts` describes the whole Railway project: three services, Postgres, variables, health checks and watch patterns. Railway builds `infra/docker/service.Dockerfile` once per service with a different `PACKAGE` variable as build argument. A push to `main` deploys the services whose files changed, after CI passes. Migrations run before a release takes traffic.

After editing the project file:

```bash
railway config plan   # shows what would change
railway config apply
```

Secrets are not in the file. `preserve()` keeps the value stored in Railway.
