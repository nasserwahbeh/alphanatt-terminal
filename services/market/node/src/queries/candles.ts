import { and, asc, desc, eq, gte, lt, sql } from 'drizzle-orm';
import { z } from 'zod';
import type { MarketDatabase } from '~/database.ts';
import { InvalidCursorError } from '~/errors.ts';
import type { DailySeries } from '~/quant/series.ts';
import { candles } from '~/schema/index.ts';
import type { CandleInsert, StoredInterval } from '~/schema/index.ts';
import { formatDate } from '~/time.ts';

/** Before the venue's first listing. */
export const CANDLE_HISTORY_START = '2017-08-01';

const INSERT_BATCH_SIZE = 1000;
const MS_PER_SECOND = 1000;
const STORED_SECONDS = { '1h': 3_600, '1d': 86_400 } as const satisfies Record<
    StoredInterval,
    number
>;

/** A Monday, so weekly buckets open on the ISO week boundary. */
const BUCKET_ORIGIN = '1970-01-05T00:00:00Z';

const Cursor = z.object({ before: z.iso.datetime() });

const AggregatedRow = z.object({
    open_time: z.coerce.number(),
    open: z.number(),
    high: z.number(),
    low: z.number(),
    close: z.number(),
    volume_usd: z.number(),
});

/** How each served interval is produced from the stored ones. */
export const CANDLE_SOURCES = {
    '1h': { stored: '1h', bucketSeconds: 3_600 },
    '4h': { stored: '1h', bucketSeconds: 14_400 },
    '1d': { stored: '1d', bucketSeconds: 86_400 },
    '1w': { stored: '1d', bucketSeconds: 604_800 },
} as const satisfies Record<string, { stored: StoredInterval; bucketSeconds: number }>;

export interface ServedCandle {
    /** Unix seconds. */
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volumeUsd: number;
}

export interface CandleQuery {
    symbol: string;
    stored: StoredInterval;
    bucketSeconds: number;
    before?: Date | undefined;
    limit: number;
}

export interface CandlePageQuery {
    symbol: string;
    interval: keyof typeof CANDLE_SOURCES;
    limit: number;
    cursor: string | undefined;
}

const encodeCursor = (time: number): string =>
    Buffer.from(JSON.stringify({ before: new Date(time * MS_PER_SECOND).toISOString() })).toString(
        'base64url',
    );

const decodeCursor = (cursor: string): Date => {
    try {
        const { before } = Cursor.parse(
            JSON.parse(Buffer.from(cursor, 'base64url').toString('utf8')),
        );

        return new Date(before);
    } catch {
        throw new InvalidCursorError();
    }
};

/** The latest `limit` candles opening before `before`, oldest first. */
export const listCandles = async (
    db: MarketDatabase,
    { symbol, stored, bucketSeconds, before, limit }: CandleQuery,
): Promise<ServedCandle[]> => {
    const cutoff = before ?? new Date();
    const storedLimit = limit * (bucketSeconds / STORED_SECONDS[stored]);
    const rows = await db.execute(sql`
        select extract(epoch from bucket)::bigint as open_time,
               (array_agg(open order by open_time))[1] as open,
               max(high) as high,
               min(low) as low,
               (array_agg(close order by open_time desc))[1] as close,
               sum(volume_usd) as volume_usd
        from (
            select *,
                   date_bin(
                       make_interval(secs => ${bucketSeconds}::int),
                       open_time,
                       ${BUCKET_ORIGIN}::timestamptz
                   ) as bucket
            from ${candles}
            where symbol = ${symbol}
              and interval = ${stored}
              and open_time < ${cutoff.toISOString()}::timestamptz
            order by candles.open_time desc
            limit ${storedLimit}
        ) as bucketed
        group by bucket
        order by bucket desc
        limit ${limit}
    `);

    return z
        .array(AggregatedRow)
        .parse([...rows])
        .reverse()
        .map(({ open_time: time, volume_usd: volumeUsd, ...prices }) => ({
            time,
            ...prices,
            volumeUsd,
        }));
};

const hasOlderCandle = async (
    db: MarketDatabase,
    symbol: string,
    stored: StoredInterval,
    time: number,
): Promise<boolean> => {
    const older = await db
        .select({ openTime: candles.openTime })
        .from(candles)
        .where(
            and(
                eq(candles.symbol, symbol),
                eq(candles.interval, stored),
                lt(candles.openTime, new Date(time * MS_PER_SECOND)),
            ),
        )
        .orderBy(desc(candles.openTime))
        .limit(1);

    return older.length > 0;
};

export const readCandlePage = async (
    db: MarketDatabase,
    { symbol, interval, limit, cursor }: CandlePageQuery,
): Promise<{ candles: ServedCandle[]; nextCursor: string | null }> => {
    const { stored, bucketSeconds } = CANDLE_SOURCES[interval];
    const page = await listCandles(db, {
        symbol,
        stored,
        bucketSeconds,
        limit,
        before: cursor === undefined ? undefined : decodeCursor(cursor),
    });
    const oldest = page[0];
    const hasNextPage =
        oldest !== undefined && (await hasOlderCandle(db, symbol, stored, oldest.time));

    return { candles: page, nextCursor: hasNextPage ? encodeCursor(oldest.time) : null };
};

/** Daily bars since `from`, including the day in progress. */
export const readDailySeries = async (
    db: MarketDatabase,
    symbol: string,
    from: string,
): Promise<DailySeries> => {
    const rows = await db
        .select({
            openTime: candles.openTime,
            high: candles.high,
            low: candles.low,
            close: candles.close,
            volumeBase: candles.volumeBase,
            volumeUsd: candles.volumeUsd,
        })
        .from(candles)
        .where(
            and(
                eq(candles.symbol, symbol),
                eq(candles.interval, '1d'),
                gte(candles.openTime, new Date(from)),
            ),
        )
        .orderBy(asc(candles.openTime));

    return {
        dates: rows.map(({ openTime }) => formatDate(openTime)),
        highs: rows.map(({ high }) => high),
        lows: rows.map(({ low }) => low),
        closes: rows.map(({ close }) => close),
        volumesBase: rows.map(({ volumeBase }) => volumeBase),
        volumesUsd: rows.map(({ volumeUsd }) => volumeUsd),
    };
};

/** Open time of the newest stored candle per symbol. */
export const readLatestOpenTimes = async (
    db: MarketDatabase,
    stored: StoredInterval,
): Promise<Map<string, Date>> => {
    const latest = db
        .select({ openTime: candles.openTime })
        .from(candles)
        .where(and(eq(candles.symbol, sql`asset.symbol`), eq(candles.interval, stored)))
        .orderBy(desc(candles.openTime))
        .limit(1);
    const rows = await db.execute(sql`
        select asset.symbol, latest.open_time
        from market.assets as asset
        cross join lateral (${latest}) as latest
        where asset.is_active
    `);

    return new Map(
        z
            .array(z.object({ symbol: z.string(), open_time: z.coerce.date() }))
            .parse([...rows])
            .map(({ symbol, open_time: openTime }) => [symbol, openTime]),
    );
};

/** Inserts candles, overwriting the ones that were still open when last stored. */
export const upsertCandles = async (
    db: MarketDatabase,
    rows: readonly CandleInsert[],
): Promise<void> => {
    for (let start = 0; start < rows.length; start += INSERT_BATCH_SIZE) {
        await db
            .insert(candles)
            .values(rows.slice(start, start + INSERT_BATCH_SIZE))
            .onConflictDoUpdate({
                target: [candles.symbol, candles.interval, candles.openTime],
                set: {
                    high: sql`excluded.high`,
                    low: sql`excluded.low`,
                    close: sql`excluded.close`,
                    volumeBase: sql`excluded.volume_base`,
                    volumeUsd: sql`excluded.volume_usd`,
                },
            });
    }
};

export const deleteHourlyCandlesBefore = async (
    db: MarketDatabase,
    cutoff: Date,
): Promise<void> => {
    await db.delete(candles).where(and(eq(candles.interval, '1h'), lt(candles.openTime, cutoff)));
};
