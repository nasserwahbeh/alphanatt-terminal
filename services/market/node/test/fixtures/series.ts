import type { DailySeries } from '~/quant/series.ts';

const FIRST_DAY = Date.parse('2020-01-01');
const MS_PER_DAY = 86_400_000;

export const listDates = (length: number): string[] =>
    Array.from({ length }, (_, index) =>
        new Date(FIRST_DAY + index * MS_PER_DAY).toISOString().slice(0, 10),
    );

/** Deterministic wandering series. A longer one starts with exactly the shorter one. */
export const buildSeries = (length: number): DailySeries => {
    const closes = Array.from(
        { length },
        (_, index) => 100 + 20 * Math.sin(index / 23) + 5 * Math.sin(index * 1.7) + index / 20,
    );
    const volumesBase = closes.map((_, index) => 10 + (index % 7));

    return {
        dates: listDates(length),
        closes,
        highs: closes.map((close, index) => close + 1 + (index % 3)),
        lows: closes.map((close, index) => close - 1 - (index % 2)),
        volumesBase,
        volumesUsd: volumesBase.map((volume, index) => volume * (closes[index] ?? 0)),
    };
};
