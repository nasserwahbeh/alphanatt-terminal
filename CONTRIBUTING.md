# Contributing

Free, open-source crypto terminal. pnpm + Turbo monorepo, TypeScript only.

Read `docs/engineering-standards.md` before writing code and `docs/architecture.md` before moving a boundary. Both are enforced in review.

## Commands

```bash
pnpm db:local            # embedded Postgres on 55432, keep running
pnpm db:migrate
pnpm dev                 # market API 8080, web 3000
pnpm --filter @alphanatt/market run dev:worker   # ingestion
pnpm lint && pnpm typecheck && pnpm test && pnpm format:check
pnpm sdk:gen             # after changing services/market/node/src/contract
pnpm --filter @alphanatt/market run db:generate  # after changing a schema
```

## Boundaries

- `services/market` owns the Postgres schema `market`. `services/web` owns `auth`. Neither reads the other's tables.
- The market API contract lives in `services/market/node/src/contract`. Web reaches it only through `@alphanatt/market-sdk`. Never edit `sdk/src/generated` by hand.
- The API reads Postgres only. Every call to an external venue happens in the worker.
- Models that take more than a few milliseconds are computed by the worker and stored.

## Conventions that trip people up

- Environment variables start with `ALN_`, CSS tokens with `--<tailwind namespace>-aln-`.
- Chrome is monochrome. Colour on screen always encodes a reading.
- Never plot two scales on one pane. Put the oscillator in its own pane.
- Every data source must work without an API key. Show no synthetic or placeholder readings.
- Migrations are forward-only and idempotent.

## Deployment

Railway, from `main`. The project is described in `.railway/railway.ts`, the container recipe in `infra/docker`.
