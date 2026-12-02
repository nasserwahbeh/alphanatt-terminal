type Rgb = readonly [number, number, number];

/** Magnitude ramp, one hue, dark to bright with even lightness steps on the canvas. */
const MAGNITUDE_STOPS: readonly Rgb[] = [
    [11, 12, 14],
    [16, 29, 52],
    [19, 54, 104],
    [26, 92, 168],
    [62, 143, 224],
    [138, 194, 248],
    [232, 244, 255],
];

const RAMP_STEPS = 256;
const DIVERGING_MAX_PCT = 58;
/** Keeps weak density dark so the heavy levels carry the picture. */
const DENSITY_CONTRAST = 1.7;

const clampShare = (share: number) => Math.min(1, Math.max(0, share));

const interpolateRamp = (share: number): Rgb => {
    const position = clampShare(share) * (MAGNITUDE_STOPS.length - 1);
    const lower = MAGNITUDE_STOPS[Math.floor(position)] ?? [0, 0, 0];
    const upper = MAGNITUDE_STOPS[Math.ceil(position)] ?? lower;
    const progress = position % 1;

    return [
        lower[0] + (upper[0] - lower[0]) * progress,
        lower[1] + (upper[1] - lower[1]) * progress,
        lower[2] + (upper[2] - lower[2]) * progress,
    ];
};

/** Colour of a magnitude between 0 and 1. */
export const rampColor = (share: number): string =>
    `rgb(${interpolateRamp(share).map(Math.round).join(' ')})`;

/** CSS gradient of the magnitude ramp, for keys. */
export const RAMP_GRADIENT = `linear-gradient(to right, ${MAGNITUDE_STOPS.map(
    (stop) => `rgb(${stop.join(' ')})`,
).join(', ')})`;

/** Ramp as RGBA bytes for every 8-bit density, biased toward the dark end. */
export const RAMP_BYTES: Uint8ClampedArray = Uint8ClampedArray.from(
    Array.from({ length: RAMP_STEPS }, (_step, position) => [
        ...interpolateRamp((position / (RAMP_STEPS - 1)) ** DENSITY_CONTRAST),
        255,
    ]).flat(),
);

/** Background of a signed reading, neutral at zero and saturating at `extent`. */
export const divergingColor = (value: number, extent: number): string => {
    const share = clampShare(Math.abs(value) / extent) * DIVERGING_MAX_PCT;
    const pole = value < 0 ? 'var(--color-aln-down)' : 'var(--color-aln-up)';

    return `color-mix(in oklab, ${pole} ${share.toFixed(1)}%, var(--color-aln-raised))`;
};
