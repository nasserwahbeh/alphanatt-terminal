/** Fractional row of a price on a descending strike ladder, clamped to its ends. */
export const getStrikeRow = (strikes: readonly number[], priceUsd: number): number => {
    const below = strikes.findIndex((strike) => strike <= priceUsd);

    if (below === -1) {
        return strikes.length - 1;
    }

    const lower = strikes[below];
    const upper = strikes[below - 1];

    if (lower === undefined || upper === undefined) {
        return 0;
    }

    return below - (priceUsd - lower) / (upper - lower);
};
