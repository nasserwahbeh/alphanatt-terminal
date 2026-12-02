import { sql } from 'drizzle-orm';
import { z } from 'zod';
import type { MarketDatabase } from '~/database.ts';
import { derivativeSnapshots } from '~/schema/index.ts';
import type { DerivativeSnapshot } from '~/schema/index.ts';

const INSERT_BATCH_SIZE = 2000;

const SummaryRow = z.object({
    symbol: z.string(),
    open_interest_usd: z.number(),
    funding_rate_8h_pct: z.number().nullable(),
    matched_now_usd: z.number().nullable(),
    matched_before_usd: z.number().nullable(),
});

const HistoryRow = z.object({ hour: z.coerce.number(), open_interest_usd: z.number() });

export interface DerivativesSummary {
    openInterestUsd: number;
    fundingRate8hPct: number | null;
    /** Current and day-old open interest over the venues sampled at both times. */
    matched: { nowUsd: number; beforeUsd: number } | null;
}

/** Percent change between the two halves of `matched`, or null without a day-old sample. */
export const getOpenInterestChangePct = (matched: DerivativesSummary['matched']): number | null =>
    matched && matched.beforeUsd > 0 ? (matched.nowUsd / matched.beforeUsd - 1) * 100 : null;

/** Latest open interest and funding per symbol, summed over venues. */
export const readDerivativesSummaries = async (
    db: MarketDatabase,
): Promise<Map<string, DerivativesSummary>> => {
    const rows = await db.execute(sql`
        with latest as (
            select distinct on (symbol, venue) *
            from ${derivativeSnapshots}
            where observed_at > now() - interval '45 minutes'
            order by symbol, venue, observed_at desc
        ),
        day_old as (
            select distinct on (symbol, venue) symbol, venue, open_interest_usd
            from ${derivativeSnapshots}
            where observed_at between now() - interval '25 hours' and now() - interval '23 hours'
            order by symbol, venue, abs(extract(epoch from now() - interval '24 hours' - observed_at))
        )
        select latest.symbol,
               sum(latest.open_interest_usd) as open_interest_usd,
               sum(latest.funding_rate_8h_pct * latest.open_interest_usd)
                   / nullif(sum(latest.open_interest_usd)
                       filter (where latest.funding_rate_8h_pct is not null), 0)
                   as funding_rate_8h_pct,
               sum(latest.open_interest_usd)
                   filter (where day_old.symbol is not null) as matched_now_usd,
               sum(day_old.open_interest_usd) as matched_before_usd
        from latest
        left join day_old on day_old.symbol = latest.symbol and day_old.venue = latest.venue
        group by latest.symbol
    `);

    return new Map(
        z
            .array(SummaryRow)
            .parse([...rows])
            .map((row) => [
                row.symbol,
                {
                    openInterestUsd: row.open_interest_usd,
                    fundingRate8hPct: row.funding_rate_8h_pct,
                    matched:
                        row.matched_now_usd === null || row.matched_before_usd === null
                            ? null
                            : { nowUsd: row.matched_now_usd, beforeUsd: row.matched_before_usd },
                },
            ]),
    );
};

/**
 * Hourly open interest keyed by the unix second the hour starts at, from the one venue with the
 * longest record, so a venue joining later does not read as new positions.
 */
export const readHourlyOpenInterest = async (
    db: MarketDatabase,
    symbol: string,
    from: Date,
): Promise<Map<number, number>> => {
    const rows = await db.execute(sql`
        with reference_venue as (
            select venue
            from ${derivativeSnapshots}
            where symbol = ${symbol}
            group by venue
            order by min(observed_at), venue
            limit 1
        )
        select distinct on (hour)
               extract(epoch from date_trunc('hour', observed_at))::bigint as hour,
               open_interest_usd
        from ${derivativeSnapshots}
        where symbol = ${symbol}
          and venue = (select venue from reference_venue)
          and observed_at >= ${from.toISOString()}::timestamptz
        order by hour, observed_at desc
    `);

    return new Map(
        z
            .array(HistoryRow)
            .parse([...rows])
            .map((row) => [row.hour, row.open_interest_usd]),
    );
};

export const insertDerivativeSnapshots = async (
    db: MarketDatabase,
    snapshots: readonly DerivativeSnapshot[],
): Promise<void> => {
    for (let start = 0; start < snapshots.length; start += INSERT_BATCH_SIZE) {
        await db
            .insert(derivativeSnapshots)
            .values(snapshots.slice(start, start + INSERT_BATCH_SIZE))
            .onConflictDoNothing();
    }
};

export const hasDerivativeSnapshots = async (db: MarketDatabase): Promise<boolean> => {
    const rows = await db
        .select({ venue: derivativeSnapshots.venue })
        .from(derivativeSnapshots)
        .limit(1);

    return rows.length > 0;
};

/**
 * Keeps the last sample of each hour once it is two days old, the one
 * {@link readHourlyOpenInterest} reads, and drops everything older than 90 days.
 */
export const compactDerivativeSnapshots = async (db: MarketDatabase): Promise<void> => {
    await db.execute(sql`
        delete from ${derivativeSnapshots} as sample
        where observed_at < now() - interval '90 days'
           or (
               observed_at between now() - interval '5 days' and now() - interval '2 days'
               and exists (
                   select 1
                   from ${derivativeSnapshots} as later
                   where later.symbol = sample.symbol
                     and later.venue = sample.venue
                     and later.observed_at > sample.observed_at
                     and later.observed_at < date_trunc('hour', sample.observed_at)
                         + interval '1 hour'
               )
           )
    `);
};
