const COLOR_VARIABLES = {
    price: '--color-aln-series-price',
    up: '--color-aln-up',
    down: '--color-aln-down',
    caution: '--color-aln-caution',
    muted: '--color-aln-text-muted',
    series1: '--color-aln-series-1',
    series2: '--color-aln-series-2',
    series3: '--color-aln-series-3',
    series4: '--color-aln-series-4',
} as const;

const CHROME_VARIABLES = {
    canvas: '--color-aln-canvas',
    overlay: '--color-aln-overlay',
    line: '--color-aln-line',
    outline: '--color-aln-outline',
    text: '--color-aln-text',
    textMuted: '--color-aln-text-muted',
} as const;

/** Semantic colour a mark may wear. */
export type ChartColor = keyof typeof COLOR_VARIABLES;

type ChromeColor = keyof typeof CHROME_VARIABLES;

export type ColorChannels = readonly [red: number, green: number, blue: number, alpha: number];

const channelCache = new Map<string, ColorChannels>();

/** CSS reference to a mark colour, for SVG and HTML marks. */
export const cssColor = (color: ChartColor): string => `var(${COLOR_VARIABLES[color]})`;

/** Resolves a design token to sRGB channels, which canvas APIs need. Browser only. */
export const resolveChannels = (color: ChartColor | ChromeColor): ColorChannels => {
    const cached = channelCache.get(color);

    if (cached) {
        return cached;
    }

    const variables: Record<string, string> = { ...COLOR_VARIABLES, ...CHROME_VARIABLES };
    const declared = getComputedStyle(document.documentElement).getPropertyValue(
        variables[color] ?? '',
    );
    const canvas = document.createElement('canvas');

    canvas.width = 1;
    canvas.height = 1;

    const context = canvas.getContext('2d', { willReadFrequently: true });

    if (!context) {
        return [255, 255, 255, 1];
    }

    context.fillStyle = declared;
    context.fillRect(0, 0, 1, 1);

    const [red = 0, green = 0, blue = 0, alpha = 0] = context.getImageData(0, 0, 1, 1).data;
    const channels: ColorChannels = [red, green, blue, alpha / 255];

    channelCache.set(color, channels);

    return channels;
};

/** Resolves a design token to an `rgba()` string at a given opacity. Browser only. */
export const resolveColor = (color: ChartColor | ChromeColor, opacity = 1): string => {
    const [red, green, blue, alpha] = resolveChannels(color);

    return `rgba(${red}, ${green}, ${blue}, ${alpha * opacity})`;
};
