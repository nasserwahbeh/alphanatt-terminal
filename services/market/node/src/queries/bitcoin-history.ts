import type { MarketDatabase } from '~/database.ts';
import { readDailySeries } from './candles.ts';
import { listReadings } from './readings.ts';

const BITCOIN = 'BTC';

export interface DailyPrice {
    date: string;
    priceUsd: number;
}

/** Daily bitcoin closes: exchange candles where they exist, the reference price before them. */
export const readBitcoinHistory = async (
    db: MarketDatabase,
    from: string,
): Promise<DailyPrice[]> => {
    const [references, series] = await Promise.all([
        listReadings(db, 'btc_reference_price', from),
        readDailySeries(db, BITCOIN, from),
    ]);
    const firstCandleDate = series.dates[0] ?? '9999-12-31';

    return [
        ...references
            .filter(({ date }) => date < firstCandleDate)
            .map(({ date, value }) => ({ date, priceUsd: value })),
        ...series.dates.map((date, index) => ({ date, priceUsd: series.closes[index] ?? 0 })),
    ];
};
