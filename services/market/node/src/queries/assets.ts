import { and, asc, eq, sql } from 'drizzle-orm';
import type { MarketDatabase } from '~/database.ts';
import { AssetNotFoundError } from '~/errors.ts';
import { assets } from '~/schema/index.ts';
import type { AssetRow } from '~/schema/index.ts';

export interface UniverseMember {
    symbol: string;
    name: string;
    rank: number;
    circulatingSupply: number;
    priceUsd: number;
    change1hPct: number;
    change7dPct: number;
    volume24hUsd: number;
}

export interface AssetQuote {
    symbol: string;
    priceUsd: number;
    change24hPct: number;
}

export const listActiveAssets = (db: MarketDatabase): Promise<AssetRow[]> =>
    db.select().from(assets).where(eq(assets.isActive, true)).orderBy(asc(assets.rank));

export const listActiveSymbols = async (db: MarketDatabase): Promise<string[]> => {
    const rows = await db
        .select({ symbol: assets.symbol })
        .from(assets)
        .where(eq(assets.isActive, true))
        .orderBy(asc(assets.rank));

    return rows.map(({ symbol }) => symbol);
};

/** Throws {@link AssetNotFoundError} unless `symbol` is tracked. */
export const assertTrackedAsset = async (db: MarketDatabase, symbol: string): Promise<void> => {
    const [asset] = await db
        .select({ symbol: assets.symbol })
        .from(assets)
        .where(and(eq(assets.symbol, symbol), eq(assets.isActive, true)));

    if (!asset) {
        throw new AssetNotFoundError(symbol);
    }
};

/** Makes `members` the active universe. Assets that dropped out keep their history. */
export const replaceUniverse = async (
    db: MarketDatabase,
    members: readonly UniverseMember[],
): Promise<void> => {
    await db.transaction(async (transaction) => {
        await transaction.update(assets).set({ isActive: false });
        await transaction
            .insert(assets)
            .values([...members])
            .onConflictDoUpdate({
                target: assets.symbol,
                set: {
                    name: sql`excluded.name`,
                    rank: sql`excluded.rank`,
                    circulatingSupply: sql`excluded.circulating_supply`,
                    change1hPct: sql`excluded.change_1h_pct`,
                    change7dPct: sql`excluded.change_7d_pct`,
                    volume24hUsd: sql`excluded.volume_24h_usd`,
                    isActive: true,
                },
            });
    });
};

export const updateQuotes = async (
    db: MarketDatabase,
    quotes: readonly AssetQuote[],
): Promise<void> => {
    await db.execute(sql`
        update ${assets} as asset
        set price_usd = quote.price_usd,
            change_24h_pct = quote.change_24h_pct,
            updated_at = now()
        from jsonb_to_recordset(${JSON.stringify(
            quotes.map(({ symbol, priceUsd, change24hPct }) => ({
                symbol,
                price_usd: priceUsd,
                change_24h_pct: change24hPct,
            })),
        )}::text::jsonb) as quote(
            symbol text,
            price_usd double precision,
            change_24h_pct double precision
        )
        where asset.symbol = quote.symbol
    `);
};

/** Rebuilds every sparkline from the hourly candles as four-hourly closes over seven days. */
export const refreshSparklines = async (db: MarketDatabase): Promise<void> => {
    await db.execute(sql`
        update ${assets} as asset
        set sparkline_7d = sparkline.closes
        from (
            select symbol, array_agg(close order by open_time) as closes
            from (
                select symbol,
                       open_time,
                       close,
                       row_number() over (partition by symbol order by open_time desc) as age
                from market.candles
                where interval = '1h'
                  and open_time > now() - interval '7 days'
                  and symbol in (select symbol from market.assets where is_active)
            ) as hourly
            where age % 4 = 1
            group by symbol
        ) as sparkline
        where asset.symbol = sparkline.symbol
    `);
};
