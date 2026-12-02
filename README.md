# AlphaNatt Terminal

Free, open-source crypto market terminal: prices, derivatives, options and quantitative models in one place. Live at [alphanatt.com](https://www.alphanatt.com).

- **Markets**: the largest assets with price, volume, open interest and funding, refreshed every few seconds.
- **Charts**: candles, liquidation map, volatility surface, gamma exposure, market regime, breadth, momentum, seasonality and the Bitcoin power law.
- **Indicators**: a live DCA valuation tool and a library of published TradingView scripts.

Nothing is gated. Accounts are optional.

## How it fits together

```text
 public venue APIs            Postgres                    browser
 Binance  OKX  Deribit  ──▶  market.*  ◀──  market API  ◀──  web (React Router, SSR)
 Hyperliquid  CoinPaprika      ▲            OpenAPI 3.1        │
 CoinMetrics  Alternative.me   │            typed SDK          ▼
                         market worker                      auth.*
```

| Path                   | What it owns                                                                                                   |
| ---------------------- | -------------------------------------------------------------------------------------------------------------- |
| `services/market/node` | Market data: ingestion worker, quantitative models, HTTP API                                                   |
| `services/market/sdk`  | Typed client generated from the API's OpenAPI document                                                         |
| `services/web`         | The website and user accounts                                                                                  |
| `packages/postgres`    | Pooled Postgres client, migrations, advisory locks                                                             |
| `packages/tracing`     | Structured logs, request IDs, OpenTelemetry                                                                    |
| `packages/eslint`      | Lint rules every package shares                                                                                |
| `infra`, `.railway`    | Container recipe and the Railway project                                                                       |
| `docs`                 | [Architecture](docs/architecture.md), [engineering standards](docs/engineering-standards.md), decision records |

## Run it locally

You need Node 24 and pnpm. No API keys: every data source is public.

```bash
pnpm install
cp services/market/node/.env.example services/market/node/.env
cp services/web/.env.example services/web/.env

pnpm db:local                                  # terminal 1: Postgres on port 55432, no Docker
pnpm db:migrate
pnpm --filter @alphanatt/market run dev:worker # terminal 2: fills the database
pnpm dev                                       # terminal 3: API on 8080, website on 3000
```

The first sync takes a few minutes. Charts appear as their series finish.

With Docker, `ALN_AUTH_SECRET=$(openssl rand -hex 32) docker compose up --build` starts the production-shaped stack instead.

## Check a change

```bash
pnpm lint && pnpm typecheck && pnpm test
```

## Disclaimer

AlphaNatt is a research tool. Nothing it shows is investment advice.

[MIT licence](LICENSE).
