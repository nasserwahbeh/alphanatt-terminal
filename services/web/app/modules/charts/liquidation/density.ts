/** Decodes base64 bytes, one per heatmap cell. */
export const decodeDensity = (encoded: string): Uint8Array =>
    Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));

export interface DensityGrid {
    cells: Uint8Array;
    bucketCount: number;
    priceMinUsd: number;
    priceStepUsd: number;
}

/** Cell intensity from 0 to 100 at a candle and price, or `null` outside the grid. */
export const readDensity = (grid: DensityGrid, column: number, priceUsd: number): number | null => {
    const bucket = Math.round((priceUsd - grid.priceMinUsd) / grid.priceStepUsd);
    const isInside = column >= 0 && bucket >= 0 && bucket < grid.bucketCount;
    const cell = isInside ? grid.cells[column * grid.bucketCount + bucket] : undefined;

    return cell === undefined ? null : (cell / 255) * 100;
};

/** Paints column-major cells into row-major RGBA, highest price on top, hiding cells under `threshold`. */
export const paintDensity = (
    { cells, bucketCount }: Pick<DensityGrid, 'cells' | 'bucketCount'>,
    rampBytes: Uint8ClampedArray,
    threshold: number,
): Uint8ClampedArray<ArrayBuffer> => {
    const columnCount = cells.length / bucketCount;
    const pixels = new Uint8ClampedArray(cells.length * 4);

    for (let column = 0; column < columnCount; column += 1) {
        for (let bucket = 0; bucket < bucketCount; bucket += 1) {
            const cell = cells[column * bucketCount + bucket] ?? 0;

            if (cell >= threshold && cell > 0) {
                const row = bucketCount - 1 - bucket;

                pixels.set(
                    rampBytes.subarray(cell * 4, cell * 4 + 4),
                    (row * columnCount + column) * 4,
                );
            }
        }
    }

    return pixels;
};
