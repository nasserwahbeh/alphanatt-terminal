import { describe, expect, it } from 'vitest';
import { getCallDelta, getGamma, getNormalProbability } from '~/quant/black-scholes.ts';
import { computeGammaExposure } from '~/quant/gamma-exposure.ts';
import { computeVolatilitySurface, interpolate } from '~/quant/volatility-surface.ts';
import type { OptionQuote } from '~/schema/index.ts';
import { parseOptionInstrument } from '~/venues/deribit.ts';

const NOW = new Date('2026-01-01T08:00:00Z');
const EXPIRES_AT = new Date('2027-01-01T08:00:00Z');

const buildQuote = (
    strikeUsd: number,
    type: OptionQuote['type'],
    overrides: Partial<OptionQuote> = {},
): OptionQuote => ({
    instrument: `BTC-1JAN27-${strikeUsd}-${type}`,
    currency: 'BTC',
    type,
    strikeUsd,
    expiresAt: EXPIRES_AT,
    markIvPct: 50,
    openInterest: 10,
    forwardUsd: 100,
    spotUsd: 100,
    observedAt: NOW,
    ...overrides,
});

describe('black-scholes', () => {
    it('matches published normal probabilities', () => {
        expect(getNormalProbability(0)).toBeCloseTo(0.5, 6);
        expect(getNormalProbability(1.96)).toBeCloseTo(0.975, 4);
        expect(getNormalProbability(-1.96)).toBeCloseTo(0.025, 4);
    });

    it('prices at-the-money greeks', () => {
        const terms = { forwardUsd: 100, strikeUsd: 100, volatility: 0.5, years: 1 };

        expect(getCallDelta(terms)).toBeCloseTo(0.5987, 4);
        expect(getGamma(terms)).toBeCloseTo(0.0077334, 6);
    });
});

describe('gamma exposure', () => {
    it('signs calls positive and puts negative, in dollars per one percent', () => {
        const exposure = computeGammaExposure(
            [buildQuote(100, 'call'), buildQuote(90, 'put', { openInterest: 5 })],
            NOW,
        );

        expect(exposure.strikes.map(({ strikeUsd }) => strikeUsd)).toEqual([90, 100]);
        expect(exposure.strikes[1]?.callGammaUsd).toBeCloseTo(7.7334, 3);
        expect(exposure.strikes[0]?.putGammaUsd).toBeLessThan(0);
        expect(exposure.callWallUsd).toBe(100);
        expect(exposure.putWallUsd).toBe(90);
        expect(exposure.netGammaUsd).toBeCloseTo(
            exposure.strikes.reduce((total, { netGammaUsd }) => total + netGammaUsd, 0),
        );
    });

    it('measures the move on the forward of each expiry', () => {
        const [near, far] = [100, 110].map(
            (forwardUsd) =>
                computeGammaExposure([buildQuote(forwardUsd, 'call', { forwardUsd })], NOW)
                    .netGammaUsd,
        );

        expect((far ?? 0) / (near ?? 1)).toBeCloseTo(1.1);
    });

    it('finds the spot level where dealers turn from short to long gamma', () => {
        const exposure = computeGammaExposure(
            [buildQuote(120, 'call'), buildQuote(80, 'put')],
            NOW,
        );

        expect(exposure.gammaFlipUsd).toBeGreaterThan(80);
        expect(exposure.gammaFlipUsd).toBeLessThan(120);
    });
});

describe('volatility surface', () => {
    it('reads at-the-money volatility and put skew from the smile', () => {
        const smile = [60, 70, 80, 90, 100, 110, 120, 130, 150, 200, 250];
        const quotes = smile.map((strikeUsd) =>
            buildQuote(strikeUsd, strikeUsd < 100 ? 'put' : 'call', {
                markIvPct: strikeUsd < 100 ? 50 + (100 - strikeUsd) / 2 : 50,
            }),
        );
        const surface = computeVolatilitySurface(quotes, NOW);

        expect(surface.expiries[0]?.atmIvPct).toBe(50);
        expect(surface.expiries[0]?.daysToExpiry).toBeCloseTo(365, 0);
        expect(surface.expiries[0]?.skew25dPct).toBeGreaterThan(5);
        expect(surface.ivPct[surface.moneynessPct.indexOf(-20)]?.[0]).toBeCloseTo(60);
        expect(surface.ivPct[surface.moneynessPct.indexOf(-50)]?.[0]).toBeNull();
    });

    it('does not extrapolate', () => {
        const points = [
            { x: 0, y: 1 },
            { x: 2, y: 3 },
        ];

        expect(interpolate(points, 1)).toBe(2);
        expect(interpolate(points, 0)).toBe(1);
        expect(interpolate(points, -1)).toBeNull();
        expect(interpolate(points, 3)).toBeNull();
    });
});

describe('parseOptionInstrument', () => {
    it('expires options at 08:00 UTC', () => {
        expect(parseOptionInstrument('BTC-5DEC26-60000-C')).toEqual({
            expiresAt: new Date('2026-12-05T08:00:00Z'),
            strikeUsd: 60000,
            type: 'call',
        });
        expect(parseOptionInstrument('BTC-PERPETUAL')).toBeUndefined();
    });
});
