import { Hono } from 'hono';
import type { Environment } from '~/environment.ts';
import type { MarketPostgres } from '~/database.ts';

const READINESS_TIMEOUT_MS = 800;

/** Liveness, readiness and version probes, mounted by both processes. */
export const createHealthRoutes = (postgres: MarketPostgres, environment: Environment): Hono =>
    new Hono()
        .get('/livez', (ctx) => ctx.json({ status: 'ok' }))
        .get('/readyz', async (ctx) => {
            try {
                await postgres.ping(READINESS_TIMEOUT_MS);
            } catch {
                return ctx.json({ status: 'unavailable', failing: ['postgres'] }, 503);
            }

            return ctx.json({ status: 'ok' });
        })
        .get('/version', (ctx) =>
            ctx.json({
                gitSha: environment.gitSha,
                buildTime: environment.buildTime,
                startedAt: environment.startedAt,
            }),
        );
