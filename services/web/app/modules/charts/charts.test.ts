import { describe, expect, it } from 'vitest';
import { revalidateOn, toTimeWindow } from '~/modules/charts/chart-range';
import { getStrikeRow } from '~/modules/charts/gamma/strike-position';
import { decodeDensity, paintDensity, readDensity } from '~/modules/charts/liquidation/density';
import { createPlotScale, getRoundAxis } from '~/modules/charts/plot-scale';
import { applyLivePrice, getMovingAverage, joinCandlePages } from '~/modules/charts/price-series';
import { countTrailingDays } from '~/modules/charts/trailing-run';

const createCandle = (time: number, close: number) => ({
    time,
    open: close,
    high: close + 1,
    low: close - 1,
    close,
    volumeUsd: 100,
});

describe('liquidation density', () => {
    const cells = Uint8Array.from([0, 51, 255, 102]);
    const grid = { cells, bucketCount: 2, priceMinUsd: 100, priceStepUsd: 10 };

    it('decodes the bytes the service encoded', () => {
        expect(decodeDensity(Buffer.from(cells).toString('base64'))).toEqual(cells);
    });

    it('reads the cell nearest to a price', () => {
        expect(readDensity(grid, 0, 109)).toBe(20);
        expect(readDensity(grid, 1, 100)).toBe(100);
    });

    it('answers null outside the grid', () => {
        expect(readDensity(grid, 2, 100)).toBeNull();
        expect(readDensity(grid, 0, 140)).toBeNull();
        expect(readDensity(grid, -1, 100)).toBeNull();
    });

    it('paints the highest price on the first row and hides weak cells', () => {
        const ramp = Uint8ClampedArray.from(
            Array.from({ length: 256 }, (_step, value) => [value, 0, 0, 255]).flat(),
        );
        const pixels = paintDensity(grid, ramp, 100);
        const reds = [0, 1, 2, 3].map((pixel) => pixels[pixel * 4]);
        const alphas = [0, 1, 2, 3].map((pixel) => pixels[pixel * 4 + 3]);

        expect(reds).toEqual([0, 102, 0, 255]);
        expect(alphas).toEqual([0, 255, 0, 255]);
    });
});

describe('price series', () => {
    it('joins newest-first pages and keeps the newer reading where they overlap', () => {
        const pages = [
            { candles: [createCandle(20, 2), createCandle(30, 9), createCandle(40, 4)] },
            { candles: [createCandle(10, 1), createCandle(20, 2), createCandle(30, 3)] },
        ];
        const joined = joinCandlePages(pages);

        expect(joined.map((candle) => candle.time)).toEqual([10, 20, 30, 40]);
        expect(joined[2]?.close).toBe(9);
    });

    it('stretches only the forming candle to the live price', () => {
        const live = applyLivePrice([createCandle(10, 5), createCandle(20, 5)], 9);

        expect(live[0]?.close).toBe(5);
        expect(live[1]).toMatchObject({ close: 9, high: 9, low: 4 });
    });

    it('starts the moving average at the first full window', () => {
        const candles = [1, 2, 3, 4].map((close, position) => createCandle(position, close));

        expect(getMovingAverage(candles, 3)).toEqual([
            { time: 2, value: 2 },
            { time: 3, value: 3 },
        ]);
    });
});

describe('history ranges', () => {
    it('covers the trailing days, or everything', () => {
        expect(toTimeWindow('1y', 400 * 86_400)).toEqual({ from: 35 * 86_400, to: 400 * 86_400 });
        expect(toTimeWindow('all', 1)).toBeNull();
    });

    it('reloads only for params the loader reads', () => {
        const shouldRevalidate = revalidateOn('symbol');
        const navigate = (from: string, to: string) =>
            shouldRevalidate({
                currentUrl: new URL(from, 'http://localhost'),
                nextUrl: new URL(to, 'http://localhost'),
                currentParams: {},
                nextParams: {},
                defaultShouldRevalidate: true,
            });

        expect(navigate('/charts/vams?range=1y', '/charts/vams?range=2y')).toBe(false);
        expect(navigate('/charts/vams?symbol=BTC', '/charts/vams?symbol=ETH')).toBe(true);
        expect(navigate('/charts/vams', '/charts/price')).toBe(true);
    });
});

describe('plot scales', () => {
    it('maps values to pixels and back on every kind of axis', () => {
        for (const kind of ['linear', 'log', 'sqrt'] as const) {
            const scale = createPlotScale(kind, [1, 10_000], [0, 400]);

            expect(scale.toPixel(1)).toBeCloseTo(0);
            expect(scale.toPixel(10_000)).toBeCloseTo(400);
            expect(scale.toValue(scale.toPixel(100))).toBeCloseTo(100);
        }

        expect(createPlotScale('log', [1, 10_000], [0, 400]).toPixel(100)).toBeCloseTo(200);
    });

    it('widens the domain to round ticks', () => {
        expect(getRoundAxis('linear', [39.2, 47.1], 4)).toEqual({
            domain: [38, 48],
            ticks: [38, 40, 42, 44, 46, 48],
        });
        expect(getRoundAxis('log', [0.3, 90], 4).ticks).toEqual([0.1, 1, 10, 100]);
    });
});

describe('getStrikeRow', () => {
    it('interpolates between descending strikes and clamps at the ends', () => {
        const strikes = [120, 100, 90];

        expect(getStrikeRow(strikes, 110)).toBe(0.5);
        expect(getStrikeRow(strikes, 90)).toBe(2);
        expect(getStrikeRow(strikes, 500)).toBe(0);
        expect(getStrikeRow(strikes, 1)).toBe(2);
    });
});

describe('countTrailingDays', () => {
    it('counts the run at the end', () => {
        expect(countTrailingDays([1, 2, 1, 1], (value) => value === 1)).toBe(2);
        expect(countTrailingDays([1, 1], (value) => value === 1)).toBe(2);
        expect(countTrailingDays([1, 2], (value) => value === 1)).toBe(0);
    });
});
