import { describe, expect, it } from 'vitest';
import { mapWithConcurrency } from '~/concurrency.ts';
import { mergeReadings } from '~/jobs/derivatives.ts';
import { getRetryDelayMs } from '~/jobs/scheduler.ts';
import { selectUniverse } from '~/jobs/universe.ts';
import { normaliseBaseSymbol, scaleFundingRate8hPct } from '~/venues/perpetuals.ts';

const buildCoin = (symbol: string, marketCapUsd: number, priceUsd = 10) => ({
    id: symbol.toLowerCase(),
    name: symbol,
    symbol,
    rank: 1,
    priceUsd,
    volume24hUsd: 1,
    marketCapUsd,
    change1hPct: 0,
    change7dPct: 0,
});

describe('selectUniverse', () => {
    it('drops pegged assets, ticker collisions and unlisted coins, and ranks by market cap', () => {
        const tickers = ['AAA', 'BBB', 'USDC', 'CCC'].map((symbol) => ({
            symbol,
            priceUsd: 10,
            change24hPct: 0,
        }));
        const members = selectUniverse(
            [
                buildCoin('AAA', 100),
                buildCoin('BBB', 300),
                buildCoin('USDC', 900),
                buildCoin('CCC', 800, 99),
                buildCoin('DDD', 700),
            ],
            tickers,
        );

        expect(members.map(({ symbol, rank }) => [symbol, rank])).toEqual([
            ['BBB', 1],
            ['AAA', 2],
        ]);
        expect(members[0]?.circulatingSupply).toBe(30);
    });
});

describe('perpetual readings', () => {
    it('strips contract multipliers but not names that start like one', () => {
        expect(['1000PEPE', 'kBONK', '1INCH', 'KAS'].map(normaliseBaseSymbol)).toEqual([
            'PEPE',
            'BONK',
            '1INCH',
            'KAS',
        ]);
    });

    it('normalises funding to eight hours', () => {
        expect(scaleFundingRate8hPct(0.0001, 8)).toBeCloseTo(0.01);
        expect(scaleFundingRate8hPct(0.0001, 1)).toBeCloseTo(0.08);
    });

    it('sums contracts and weights funding by open interest', () => {
        expect(
            mergeReadings([
                { symbol: 'BTC', openInterestUsd: 300, fundingRate8hPct: 0.01 },
                { symbol: 'BTC', openInterestUsd: 100, fundingRate8hPct: 0.05 },
                { symbol: 'BTC', openInterestUsd: 50, fundingRate8hPct: null },
            ]),
        ).toEqual([{ symbol: 'BTC', openInterestUsd: 450, fundingRate8hPct: 0.02 }]);
    });
});

describe('getRetryDelayMs', () => {
    it('backs off with each failure and never waits longer than the cadence', () => {
        expect([0, 1, 2, 3, 20].map((count) => getRetryDelayMs(count, 600_000))).toEqual([
            15_000, 15_000, 30_000, 60_000, 600_000,
        ]);
    });
});

describe('mapWithConcurrency', () => {
    it('settles calls in flight before rejecting and starts no more', async () => {
        const finished: number[] = [];
        const mapped = mapWithConcurrency([1, 2, 3, 4], 2, async (value) => {
            if (value === 1) {
                throw new Error('first');
            }

            await new Promise((resolve) => setTimeout(resolve, 2));
            finished.push(value);
        });

        await expect(mapped).rejects.toThrow('first');
        expect(finished).toEqual([2]);
    });

    it('keeps order and never exceeds the limit', async () => {
        let activeCount = 0;
        let highestCount = 0;

        const doubled = await mapWithConcurrency([1, 2, 3, 4, 5], 2, async (value) => {
            activeCount += 1;
            highestCount = Math.max(highestCount, activeCount);
            await new Promise((resolve) => setTimeout(resolve, 2));
            activeCount -= 1;

            return value * 2;
        });

        expect(doubled).toEqual([2, 4, 6, 8, 10]);
        expect(highestCount).toBe(2);
    });
});
