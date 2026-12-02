import { describe, expect, it } from 'vitest';
import { computeLiquidationMap } from '~/quant/liquidation-map.ts';

const flatCandle = {
    open: 100,
    high: 100.1,
    low: 99.9,
    close: 100,
    volumeUsd: 1000,
    openInterestUsd: null,
};

describe('computeLiquidationMap', () => {
    it('places clusters at the leverage offsets on both sides of price', () => {
        const map = computeLiquidationMap(Array.from({ length: 50 }, () => flatCandle));

        expect(map.density).toHaveLength(50 * map.bucketCount);
        expect(map.longClusters.every(({ priceUsd }) => priceUsd < 100)).toBe(true);
        expect(map.shortClusters.every(({ priceUsd }) => priceUsd >= 100)).toBe(true);
        expect(map.shortClusters.some(({ distancePct }) => Math.abs(distancePct - 10) < 0.5)).toBe(
            true,
        );
    });

    it('clears levels that price trades through', () => {
        const sweep = { ...flatCandle, low: 88, volumeUsd: 0 };
        const before = computeLiquidationMap([
            ...Array.from({ length: 50 }, () => flatCandle),
            {
                ...flatCandle,
                volumeUsd: 0,
            },
        ]);
        const after = computeLiquidationMap([
            ...Array.from({ length: 50 }, () => flatCandle),
            sweep,
        ]);
        const nearTenPercent = ({ distancePct }: { distancePct: number }) =>
            Math.abs(distancePct + 10) < 0.5;

        expect(before.longClusters.find(nearTenPercent)?.intensity).toBeGreaterThan(10);
        expect(after.longClusters.find(nearTenPercent)?.intensity ?? 0).toBeLessThan(
            before.longClusters.find(nearTenPercent)?.intensity ?? 0,
        );
    });
});
