import { describe, expect, it } from 'vitest';
import {
    formatCompactUsd,
    formatOrdinal,
    formatPriceTicks,
    formatSigned,
    formatSignedPct,
} from '~/format';

describe('signed readings', () => {
    it('uses a minus sign and drops the sign of anything that rounds to zero', () => {
        expect(formatSigned(-1.234)).toBe('−1.23');
        expect(formatSigned(0.5, 1)).toBe('+0.5');
        expect(formatSigned(-0.00001, 4)).toBe('0.0000');
        expect(formatSigned(null)).toBe('–');
        expect(formatSignedPct(-0.001)).toBe('0.00%');
    });

    it('keeps two decimals so columns line up', () => {
        expect(formatCompactUsd(17_400_000_000)).toBe('$17.40B');
        expect(formatCompactUsd(-71_900_000)).toBe('−$71.90M');
    });
});

describe('formatPriceTicks', () => {
    it('gives one axis the same number of decimals throughout', () => {
        expect(formatPriceTicks([60_000, 62_500])).toEqual(['$60,000', '$62,500']);
        expect(formatPriceTicks([0.9, 0.95, 1])).toEqual(['$0.90', '$0.95', '$1.00']);
    });

    it('shortens an axis that spans many orders of magnitude', () => {
        expect(formatPriceTicks([0.1, 100, 1_000_000])).toEqual(['$0.1', '$100', '$1M']);
    });
});

describe('formatOrdinal', () => {
    it.each([
        [1, '1st'],
        [2, '2nd'],
        [11, '11th'],
        [23, '23rd'],
        [47, '47th'],
    ])('writes %i as %s', (rank, text) => {
        expect(formatOrdinal(rank)).toBe(text);
    });
});
