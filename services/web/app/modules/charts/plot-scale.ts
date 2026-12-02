export type ScaleKind = 'linear' | 'log' | 'sqrt';

interface Transform {
    apply: (value: number) => number;
    invert: (value: number) => number;
}

export interface PlotScale {
    toPixel: (value: number) => number;
    toValue: (pixel: number) => number;
}

const TRANSFORMS: Record<ScaleKind, Transform> = {
    linear: { apply: (value) => value, invert: (value) => value },
    log: { apply: Math.log10, invert: (value) => 10 ** value },
    sqrt: { apply: Math.sqrt, invert: (value) => value ** 2 },
};

const ROUND_STEPS = [1, 2, 5, 10];

/** Maps a value domain onto pixels through a transform. */
export const createPlotScale = (
    kind: ScaleKind,
    [lowest, highest]: readonly [number, number],
    [startPixel, endPixel]: readonly [number, number],
): PlotScale => {
    const { apply, invert } = TRANSFORMS[kind];
    const origin = apply(lowest);
    const span = apply(highest) - origin || 1;

    return {
        toPixel: (value) => startPixel + ((apply(value) - origin) / span) * (endPixel - startPixel),
        toValue: (pixel) =>
            invert(origin + ((pixel - startPixel) / (endPixel - startPixel)) * span),
    };
};

/** Round step that splits `span` into about `count` parts. */
export const getRoundStep = (span: number, count: number): number => {
    const rough = span / Math.max(1, count);
    const magnitude = 10 ** Math.floor(Math.log10(rough));
    const factor = ROUND_STEPS.find((step) => step * magnitude >= rough) ?? 10;

    return factor * magnitude;
};

/** Widens a domain to round values and lists the ticks inside it. Log axes tick on decades. */
export const getRoundAxis = (
    kind: ScaleKind,
    [lowest, highest]: readonly [number, number],
    count: number,
): { domain: [number, number]; ticks: number[] } => {
    if (kind === 'log') {
        const first = Math.floor(Math.log10(lowest));
        const last = Math.ceil(Math.log10(highest));

        return {
            domain: [10 ** first, 10 ** last],
            ticks: Array.from(
                { length: last - first + 1 },
                (_tick, position) => 10 ** (first + position),
            ),
        };
    }

    const step = getRoundStep(highest - lowest || 1, count);
    const first = Math.floor(lowest / step);
    const last = Math.ceil(highest / step);

    return {
        domain: [first * step, last * step],
        ticks: Array.from({ length: last - first + 1 }, (_tick, position) =>
            Number(((first + position) * step).toPrecision(12)),
        ),
    };
};
