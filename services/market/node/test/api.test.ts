import { resolve } from 'node:path';
import { Writable } from 'node:stream';
import { sql } from 'drizzle-orm';
import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { createLogger } from '@alphanatt/tracing';
import { createApp } from '~/app.ts';
import { AssetList, CandlePage } from '~/contract/assets.ts';
import { LiquidationMap } from '~/contract/liquidation-map.ts';
import { Overview } from '~/contract/overview.ts';
import { Problem } from '~/contract/primitives.ts';
import { connectDatabase } from '~/database.ts';
import { replaceUniverse, refreshSparklines, updateQuotes } from '~/queries/assets.ts';
import { upsertCandles } from '~/queries/candles.ts';
import {
    compactDerivativeSnapshots,
    getOpenInterestChangePct,
    insertDerivativeSnapshots,
    readDerivativesSummaries,
} from '~/queries/derivatives.ts';
import { writeModelSnapshot } from '~/queries/models.ts';
import { CANDLE_JOBS, recordSuccess } from '~/queries/sync.ts';
import { derivativeSnapshots } from '~/schema/index.ts';

const MS_PER_HOUR = 3_600_000;
const HOURLY_CANDLES = 400;

const postgres = connectDatabase({
    url:
        process.env['ALN_TEST_DATABASE_URL'] ??
        'postgres://alphanatt:alphanatt@localhost:55432/alphanatt_test',
    applicationName: 'market-test',
    maxConnections: 4,
});
const app = createApp({
    postgres,
    environment: {
        databaseUrl: '',
        port: 0,
        logLevel: 'fatal',
        gitSha: 'test-sha',
        buildTime: 'unknown',
        startedAt: new Date().toISOString(),
    },
    logger: createLogger({
        service: 'market-test',
        level: 'fatal',
        redact: [],
        destination: new Writable({
            write: (_chunk, _encoding, callback) => {
                callback();
            },
        }),
    }),
});

const getHoursAgo = (hours: number): Date => new Date(Date.now() - hours * MS_PER_HOUR);

const addAssets = () =>
    replaceUniverse(
        postgres.db,
        ['BTC', 'ETH'].map((symbol, index) => ({
            symbol,
            name: symbol,
            rank: index + 1,
            circulatingSupply: 20,
            priceUsd: 100,
            change1hPct: 1,
            change7dPct: 7,
            volume24hUsd: 1000,
        })),
    );

const addHourlyCandles = async () => {
    const currentHour = Math.floor(Date.now() / MS_PER_HOUR) * MS_PER_HOUR;

    await recordSuccess(postgres.db, CANDLE_JOBS['1h'], 1);
    await upsertCandles(
        postgres.db,
        Array.from({ length: HOURLY_CANDLES }, (_, index) => ({
            symbol: 'BTC',
            interval: '1h' as const,
            openTime: new Date(currentHour - (HOURLY_CANDLES - 1 - index) * MS_PER_HOUR),
            open: 100 + index,
            high: 102 + index,
            low: 99 + index,
            close: 101 + index,
            volumeBase: 1,
            volumeUsd: 100,
        })),
    );
};

beforeAll(async () => {
    await postgres.migrate({
        folder: resolve(import.meta.dirname, '../drizzle'),
        table: 'market_migrations',
    });
});

beforeEach(async () => {
    await postgres.db.execute(sql`
        truncate market.assets, market.candles, market.derivative_snapshots,
                 market.option_quotes, market.daily_readings, market.model_snapshots,
                 market.sync_state
    `);
});

afterAll(() => postgres.close(1));

describe('probes', () => {
    it('reports liveness, readiness and version', async () => {
        expect((await app.request('/livez')).status).toBe(200);
        expect((await app.request('/readyz')).status).toBe(200);
        expect(await (await app.request('/version')).json()).toMatchObject({ gitSha: 'test-sha' });
    });
});

describe('problems', () => {
    it.each([
        ['/v1/assets', 503],
        ['/v1/market-regime', 503],
        ['/v1/volatility-surface', 503],
        ['/v1/vwap-momentum?symbol=NOPE', 404],
        ['/v1/vwap-momentum?symbol=no-pe', 422],
        ['/v1/nothing', 404],
    ])('answers %s with %i problem details', async (path, status) => {
        const response = await app.request(path);

        expect(response.status).toBe(status);
        expect(response.headers.get('content-type')).toBe('application/problem+json');
        expect(Problem.parse(await response.json()).status).toBe(status);
    });

    it('rejects a cursor it did not issue', async () => {
        await addAssets();

        const response = await app.request('/v1/assets/BTC/candles?cursor=bogus');

        expect(response.status).toBe(422);
    });
});

describe('assets', () => {
    it('prices assets from the latest quote and fills sparklines from hourly candles', async () => {
        await addAssets();
        await addHourlyCandles();
        await updateQuotes(postgres.db, [{ symbol: 'BTC', priceUsd: 500, change24hPct: 3 }]);
        await refreshSparklines(postgres.db);

        const response = await app.request('/v1/assets');
        const { assets } = AssetList.parse(await response.json());

        expect(response.headers.get('cache-control')).toContain('max-age=10');
        expect(assets[0]).toMatchObject({
            symbol: 'BTC',
            priceUsd: 500,
            change24hPct: 3,
            marketCapUsd: 10_000,
            openInterestUsd: null,
        });
        expect(assets[0]?.sparkline7d).toHaveLength(42);
        expect(assets[0]?.sparkline7d.at(-1)).toBe(101 + HOURLY_CANDLES - 1);
        expect(assets[1]?.sparkline7d).toEqual([]);
    });

    it('answers a matching ETag with 304', async () => {
        await addAssets();

        const first = await app.request('/v1/assets');
        const second = await app.request('/v1/assets', {
            headers: { 'if-none-match': first.headers.get('etag') ?? '' },
        });

        expect(second.status).toBe(304);
    });
});

describe('candles', () => {
    it('pages backwards without gaps or overlaps', async () => {
        await addAssets();
        await addHourlyCandles();

        const readPage = async (cursor: string | null) => {
            const query = cursor === null ? '' : `&cursor=${cursor}`;
            const response = await app.request(
                `/v1/assets/BTC/candles?interval=1h&limit=150${query}`,
            );

            return CandlePage.parse(await response.json());
        };
        const newest = await readPage(null);
        const middle = await readPage(newest.nextCursor);
        const oldest = await readPage(middle.nextCursor);
        const times = [...oldest.candles, ...middle.candles, ...newest.candles].map(
            ({ time }) => time,
        );

        expect(oldest.nextCursor).toBeNull();
        expect(times).toHaveLength(HOURLY_CANDLES);
        expect(
            times.every((time, index) => index === 0 || time - (times[index - 1] ?? 0) === 3600),
        ).toBe(true);
    });

    it('pages across a gap longer than a page', async () => {
        const times = [1000, 999, 1, 0].map(getHoursAgo);

        await addAssets();
        await upsertCandles(
            postgres.db,
            times.map((openTime) => ({
                symbol: 'BTC',
                interval: '1h' as const,
                openTime,
                open: 1,
                high: 1,
                low: 1,
                close: 1,
                volumeBase: 1,
                volumeUsd: 1,
            })),
        );

        const newest = CandlePage.parse(
            await (await app.request('/v1/assets/BTC/candles?interval=1h&limit=2')).json(),
        );
        const oldest = CandlePage.parse(
            await (
                await app.request(
                    `/v1/assets/BTC/candles?interval=1h&limit=2&cursor=${newest.nextCursor}`,
                )
            ).json(),
        );

        expect(oldest.candles).toHaveLength(2);
        expect(oldest.nextCursor).toBeNull();
    });

    it('aggregates four-hour candles on the UTC grid', async () => {
        await addAssets();
        await addHourlyCandles();

        const response = await app.request('/v1/assets/BTC/candles?interval=4h&limit=3');
        const { candles } = CandlePage.parse(await response.json());
        const complete = candles[1];

        expect(candles).toHaveLength(3);
        expect((complete?.time ?? 1) % 14_400).toBe(0);
        expect((complete?.close ?? 0) - (complete?.open ?? 0)).toBe(4);
        expect((complete?.high ?? 0) - (complete?.low ?? 0)).toBe(6);
        expect(complete?.volumeUsd).toBe(400);
    });
});

describe('open interest change', () => {
    it('compares only the venues sampled at both times', async () => {
        await insertDerivativeSnapshots(postgres.db, [
            { venue: 'okx', symbol: 'BTC', observedAt: getHoursAgo(24.9), openInterestUsd: 900 },
            { venue: 'okx', symbol: 'BTC', observedAt: getHoursAgo(24), openInterestUsd: 100 },
            { venue: 'okx', symbol: 'BTC', observedAt: getHoursAgo(0.1), openInterestUsd: 110 },
            { venue: 'bybit', symbol: 'BTC', observedAt: getHoursAgo(0.1), openInterestUsd: 890 },
            { venue: 'bybit', symbol: 'ETH', observedAt: getHoursAgo(0.1), openInterestUsd: 500 },
        ]);

        const summaries = await readDerivativesSummaries(postgres.db);
        const bitcoin = summaries.get('BTC');
        const ether = summaries.get('ETH');

        expect(bitcoin?.openInterestUsd).toBe(1000);
        expect(getOpenInterestChangePct(bitcoin?.matched ?? null)).toBeCloseTo(10);
        expect(ether?.matched).toBeNull();
        expect(getOpenInterestChangePct(ether?.matched ?? null)).toBeNull();
    });

    it('applies the same rule to the market-wide total', async () => {
        await writeModelSnapshot(postgres.db, 'market_totals', {
            marketCapUsd: 1,
            marketCapChange24hPct: 1,
            volume24hUsd: 1,
            btcDominancePct: 50,
        });
        await insertDerivativeSnapshots(postgres.db, [
            { venue: 'okx', symbol: 'BTC', observedAt: getHoursAgo(24), openInterestUsd: 100 },
            { venue: 'okx', symbol: 'BTC', observedAt: getHoursAgo(0.1), openInterestUsd: 105 },
            { venue: 'bybit', symbol: 'ETH', observedAt: getHoursAgo(0.1), openInterestUsd: 500 },
        ]);

        const overview = Overview.parse(await (await app.request('/v1/overview')).json());

        expect(overview.openInterestUsd).toBe(605);
        expect(overview.openInterestChange24hPct).toBeCloseTo(5);
        expect(overview.breadth).toBeNull();
    });

    it('thins old samples to one an hour', async () => {
        const hour = Math.floor(getHoursAgo(72).getTime() / MS_PER_HOUR) * MS_PER_HOUR;

        await insertDerivativeSnapshots(
            postgres.db,
            [0, 10, 20].map((minutes) => ({
                venue: 'okx',
                symbol: 'BTC',
                observedAt: new Date(hour + minutes * 60_000),
                openInterestUsd: 1,
            })),
        );
        await compactDerivativeSnapshots(postgres.db);

        const remaining = await postgres.db.select().from(derivativeSnapshots);

        expect(remaining.map(({ observedAt }) => observedAt.getTime())).toEqual([
            hour + 20 * 60_000,
        ]);
    });
});

describe('liquidation map', () => {
    it('encodes one byte per price bucket and candle', async () => {
        await addAssets();
        await addHourlyCandles();

        const response = await app.request('/v1/liquidation-map?symbol=BTC&range=14d');
        const map = LiquidationMap.parse(await response.json());

        expect(map.candles).toHaveLength(336);
        expect(Buffer.from(map.density, 'base64')).toHaveLength(336 * map.bucketCount);
        expect(map.profile).toHaveLength(map.bucketCount);
    });

    it('is not ready until the first backfill is complete', async () => {
        await addAssets();
        await addHourlyCandles();
        await postgres.db.execute(sql`truncate market.sync_state`);

        expect((await app.request('/v1/liquidation-map')).status).toBe(503);
    });
});

describe('job locks', () => {
    it('lets one replica in at a time', async () => {
        let isNestedExecuted = true;
        const isExecuted = await postgres.withLock('market:test', async () => {
            isNestedExecuted = await postgres.withLock('market:test', () => Promise.resolve());
        });

        expect(isExecuted).toBe(true);
        expect(isNestedExecuted).toBe(false);
    });
});
