import type { Candle } from '@alphanatt/market-sdk';
import type { PlotPoint } from './time-series/plot-spec';

/** Oldest-first candles from newest-first pages. Where pages overlap, the newer page wins. */
export const joinCandlePages = (pages: readonly { candles: readonly Candle[] }[]): Candle[] => [
    ...new Map(
        pages
            .toReversed()
            .flatMap((page) => page.candles)
            .map((candle) => [candle.time, candle]),
    ).values(),
];

/** Moves the forming candle to the latest traded price. */
export const applyLivePrice = (candles: readonly Candle[], price: number | null): Candle[] => {
    const last = candles.at(-1);

    if (!last || price === null) {
        return [...candles];
    }

    return [
        ...candles.slice(0, -1),
        {
            ...last,
            close: price,
            high: Math.max(last.high, price),
            low: Math.min(last.low, price),
        },
    ];
};

/** Simple moving average of closes, starting once `length` candles exist. */
export const getMovingAverage = (candles: readonly Candle[], length: number): PlotPoint[] => {
    let sum = 0;

    return candles.flatMap((candle, position) => {
        sum += candle.close - (candles[position - length]?.close ?? 0);

        return position < length - 1 ? [] : [{ time: candle.time, value: sum / length }];
    });
};
