# Market service

Owns market data for the terminal: what is tracked, what is stored and how every model is computed. Two processes share one codebase and one Postgres schema, `market`.

- **API** (`src/api.ts`) serves the contract in `src/contract`. It reads Postgres only and never calls a venue.
- **Worker** (`src/worker.ts`) keeps Postgres current. Each job holds an advisory lock, records its outcome in `market.sync_state` and fails on its own without stopping the others.

## Jobs

| Job                | Source                                   | Cadence | Writes                                              |
| ------------------ | ---------------------------------------- | ------- | --------------------------------------------------- |
| `universe`         | CoinPaprika, Binance spot                | 10 min  | `assets`, market totals                             |
| `quotes`           | Binance spot                             | 20 s    | `assets` prices and 24h change                      |
| `hourly-candles`   | Binance spot                             | 2 min   | `candles` (370 days), sparklines                    |
| `daily-candles`    | Binance spot                             | 5 min   | `candles` (since August 2017)                       |
| `derivatives`      | OKX, Hyperliquid, Bitget, Bybit, Binance | 10 min  | `derivative_snapshots`                              |
| `options`          | Deribit                                  | 5 min   | `option_quotes`                                     |
| `volatility-index` | Deribit DVOL                             | 10 min  | `daily_readings`                                    |
| `sentiment`        | alternative.me                           | 30 min  | `daily_readings`                                    |
| `reference-price`  | CoinMetrics community                    | 6 h     | `daily_readings` (bitcoin since 2010)               |
| `model:*`          | stored candles and readings              | 30 min  | `model_snapshots`                                   |
| `retention`        | none                                     | 12 h    | prunes hourly candles, thins and prunes derivatives |

Every source is public and keyless. Bybit and Binance futures refuse some hosting regions. Those venues are then skipped, and open interest covers the ones that answer. The 24-hour change compares only venues sampled at both times.

Market regime, breadth, power law and DCA valuation are computed by the worker. The liquidation map, volatility surface, gamma exposure, seasonality, VWAP momentum and volatility-adjusted momentum are computed per request from stored rows.

## Limits

Measured on one developer machine against the local Postgres with the full data set, about 150 MB.

| Process | Memory                       | Connections | Load                                                                 |
| ------- | ---------------------------- | ----------- | -------------------------------------------------------------------- |
| API     | 430 MB peak at that load     | 10          | 130 requests/s over all routes with 8 clients, p50 51 ms, p95 134 ms |
| Worker  | 260 MB peak while models run | 20          | none, jobs run on their own cadence                                  |

The API is bound by one CPU core. Past that, requests queue and latency grows. It keeps no state, so more replicas add throughput until the database's connection limit. A second worker adds redundancy, not speed: each job runs on one replica at a time.

A job that fails is retried after 15 seconds, then after twice as long each time, up to its own cadence.

## Running it

```bash
pnpm db:local                                  # from the repository root, leave running
cp .env.example .env
pnpm --filter @alphanatt/market run db:migrate
pnpm --filter @alphanatt/market run dev:worker
pnpm --filter @alphanatt/market run dev
```

An empty database is fully backfilled in a few minutes. Until then routes answer 503 with problem details.

In production run `node dist/migrate.js` before each release, then `node --import @alphanatt/tracing/register dist/api.js` and the same for `dist/worker.js`.

## Changing things

- **Contract:** edit `src/contract`, then `pnpm --filter @alphanatt/market-sdk run sdk:gen` and commit the generated client.
- **Schema:** edit `src/schema`, then `pnpm --filter @alphanatt/market run db:generate`. Migrations are forward-only and must be safe to apply twice.
- **Tests:** `pnpm --filter @alphanatt/market run test` uses `ALN_TEST_DATABASE_URL`, by default the `alphanatt_test` database of the local server.
