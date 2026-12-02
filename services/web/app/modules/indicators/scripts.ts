export const SCRIPT_CATEGORIES = [
    'Trend',
    'Momentum',
    'Volatility',
    'Volume',
    'Statistical',
] as const;

export type ScriptCategory = (typeof SCRIPT_CATEGORIES)[number];

export interface PublishedScript {
    id: string;
    title: string;
    category: ScriptCategory;
    /** What the script computes and how to read it. */
    summary: string;
    /** What the screenshot shows. */
    imageAlt: string;
    imageHeight: number;
    url: string;
}

/** Every screenshot is exported at this width. */
export const SCRIPT_IMAGE_WIDTH = 960;

export const PUBLISHED_SCRIPTS: readonly PublishedScript[] = [
    {
        id: 'adaptive-volatility-bands',
        title: 'Adaptive Volatility Bands',
        category: 'Volatility',
        summary:
            'Bands around a moving average that widen with volatility and lean with trend strength. Price at an outer band is stretched for current conditions.',
        imageAlt: 'Bitcoin candles inside shaded upper and lower volatility bands',
        imageHeight: 347,
        url: 'https://www.tradingview.com/script/AddrGn5u-Adaptive-Volatility-Bands-AlphaNatt/',
    },
    {
        id: 'mesa-adaptive-ehlers-flow',
        title: 'MESA Adaptive Ehlers Flow',
        category: 'Trend',
        summary:
            'A moving average whose speed follows the dominant cycle, measured with John Ehlers’ MESA method. Colour flips mark a change of direction.',
        imageAlt: 'Bitcoin candles with an adaptive average that changes colour with the trend',
        imageHeight: 349,
        url: 'https://www.tradingview.com/script/9SZSadPm-MESA-Adaptive-Ehlers-Flow-AlphaNatt/',
    },
    {
        id: 'fisher-volume-transform',
        title: 'Fisher Volume Transform',
        category: 'Volume',
        summary:
            'Applies the Fisher Transform to price, which sharpens turning points, and weights it by volume. Extremes backed by volume are more likely reversal areas.',
        imageAlt: 'Crypto market cap above an oscillator swinging between peaks and troughs',
        imageHeight: 349,
        url: 'https://www.tradingview.com/script/fpDEoqVB-Fisher-Volume-Transform-AlphaNatt/',
    },
    {
        id: 'hurst-momentum-oscillator',
        title: 'Hurst Momentum Oscillator',
        category: 'Momentum',
        summary:
            'Uses the Hurst exponent to tell trending from mean-reverting conditions, then adjusts its momentum reading to suit. Follow it in trends, fade it in ranges.',
        imageAlt:
            'Crypto market cap above a momentum histogram with long positive and negative runs',
        imageHeight: 349,
        url: 'https://www.tradingview.com/script/Sc9Ls8Kx-Hurst-Momentum-Oscillator-AlphaNatt/',
    },
    {
        id: 'ml-gaussian-mixture-model',
        title: 'Gaussian Mixture Model',
        category: 'Statistical',
        summary:
            'Groups recent returns into regimes with an unsupervised mixture model and scales momentum by the regime that fits best. Shaded columns mark regime changes.',
        imageAlt: 'Crypto market cap above a momentum area chart with shaded regime columns',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/Ak2YzGrb-Machine-Learning-Gaussian-Mixture-Model-AlphaNatt/',
    },
    {
        id: 'holographic-market-microstructure',
        title: 'Holographic Market Microstructure',
        category: 'Volume',
        summary:
            'Draws liquidity gaps, order-flow imbalance and structure breaks inferred from candles and volume as shaded zones. Dense zones mark contested prices.',
        imageAlt: 'Bitcoin candles overlaid with translucent zones of inferred liquidity',
        imageHeight: 388,
        url: 'https://www.tradingview.com/script/0Nz4M9e7-Holographic-Market-Microstructure-AlphaNatt/',
    },
    {
        id: 'seasonal-performance-analyzer',
        title: 'Seasonal Performance Analyzer',
        category: 'Statistical',
        summary:
            'Overlays every past year of a chosen calendar month, rebased to 100, with their average. Shows how typical or scattered that month has been.',
        imageAlt: 'One line per year fanning out from 100 across the days of November',
        imageHeight: 385,
        url: 'https://www.tradingview.com/script/fYsEZUjT-Seasonal-Performance-Analyzer-AlphaNatt/',
    },
    {
        id: 'velocity-pressure-index',
        title: 'Velocity Pressure Index',
        category: 'Momentum',
        summary:
            'Combines the speed of price with the volume behind it into one oscillator and a signal line. Crosses near the extremes mark fading pressure.',
        imageAlt: 'Bitcoin candles above a two-line oscillator moving between its extremes',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/1jOINpEP-Velocity-Pressure-Index-AlphaNatt/',
    },
    {
        id: 'arnaud-legoux-gaussian-flow',
        title: 'Arnaud Legoux Gaussian Flow',
        category: 'Trend',
        summary:
            'An Arnaud Legoux moving average with bands from a Gaussian fit of recent prices. The line gives direction, the bands show how far price has strayed.',
        imageAlt: 'Bitcoin candles around a smooth average with variable-width bands',
        imageHeight: 347,
        url: 'https://www.tradingview.com/script/3s7QUtLB-Arnaud-Legoux-Gaussian-Flow-AlphaNatt/',
    },
    {
        id: 'savitzky-golay-hampel-filter',
        title: 'Savitzky-Golay Hampel Filter',
        category: 'Trend',
        summary:
            'Removes outliers with a Hampel filter, then fits a Savitzky-Golay polynomial. Keeps the shape of swings that a plain average would flatten.',
        imageAlt: 'Crypto market cap with a smoothed line coloured by its slope',
        imageHeight: 387,
        url: 'https://www.tradingview.com/script/JqSLVPrd-Savitzky-Golay-Hampel-Filter-AlphaNatt/',
    },
    {
        id: 'laguerre-kalman-adaptive-filter',
        title: 'Laguerre-Kalman Adaptive Filter',
        category: 'Trend',
        summary:
            'Passes price through a Laguerre filter and a Kalman estimator to get a smooth line with little lag. Colour follows the slope.',
        imageAlt: 'Crypto market cap with a low-lag trend line that changes colour at turns',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/0MuGoMLA-Laguerre-Kalman-Adaptive-Filter-AlphaNatt/',
    },
    {
        id: 'quantum-dip-hunter',
        title: 'Quantum Dip Hunter',
        category: 'Momentum',
        summary:
            'Flags dips below a moving support level and scores each one, showing only those above a quality threshold. Vertical marks are past qualifying dips.',
        imageAlt: 'Bitcoin with a stepped support line and vertical marks at qualifying dips',
        imageHeight: 347,
        url: 'https://www.tradingview.com/script/BT8Kfrrh-Quantum-Dip-Hunter-AlphaNatt/',
    },
    {
        id: 'momentum-volatility-ratio',
        title: 'Momentum Volatility Ratio',
        category: 'Volatility',
        summary:
            'Divides each price impulse by the asset’s own volatility, with standard deviation bands. Readings beyond the bands are large for that asset.',
        imageAlt: 'Bitcoin candles above a ratio histogram inside wave-like deviation bands',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/3bATitIX-Momentum-Volatility-Ratio-AlphaNatt/',
    },
    {
        id: 'dynamic-momentum-bands',
        title: 'Dynamic Momentum Bands',
        category: 'Volatility',
        summary:
            'A moving average channel that widens with volatility and shifts with RSI. Riding the upper band signals strength, a return inside signals a pause.',
        imageAlt: 'Crypto market cap travelling inside a shaded momentum channel',
        imageHeight: 347,
        url: 'https://www.tradingview.com/script/zTfqs2OM-Dynamic-Momentum-Bands-AlphaAlgos/',
    },
    {
        id: 'dynamic-volume-profile-oscillator',
        title: 'Dynamic Volume Profile Oscillator',
        category: 'Volume',
        summary:
            'Measures how far price sits from the level where most recent volume traded. Extremes show price extended from its volume-weighted balance.',
        imageAlt: 'Crypto market cap above a volume oscillator with adaptive bands',
        imageHeight: 350,
        url: 'https://www.tradingview.com/script/UKGKPPqM-Dynamic-Volume-Profile-Oscillator-AlphaAlgos/',
    },
    {
        id: 'multi-oscillator-adaptive-kernel',
        title: 'Multi-Oscillator Adaptive Kernel',
        category: 'Momentum',
        summary:
            'Averages several classic oscillators and smooths them with a kernel. One line above or below zero replaces a stack of conflicting readings.',
        imageAlt: 'Crypto market cap above a smooth combined oscillator around zero',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/TwEVMIVo-Multi-Oscillator-Adaptive-Kernel-AlphaAlgos/',
    },
    {
        id: 'butterworth-filtered-median',
        title: 'Butterworth Filtered Median',
        category: 'Trend',
        summary:
            'Takes a rolling median, then a Butterworth low-pass filter. Suits long timeframes where single spikes should not move the trend line.',
        imageAlt: 'Several years of crypto market cap with a slow, smooth trend line',
        imageHeight: 348,
        url: 'https://www.tradingview.com/script/SYXqzk7V-Smoothed-Low-Pass-Butterworth-Filtered-Median-AlphaAlgos/',
    },
];

/** Scripts in a category whose title or summary contains the search text. */
export const filterScripts = (
    category: ScriptCategory | null,
    searchText: string,
): PublishedScript[] => {
    const needle = searchText.trim().toLowerCase();

    return PUBLISHED_SCRIPTS.filter(
        (script) =>
            (category === null || script.category === category) &&
            `${script.title} ${script.summary}`.toLowerCase().includes(needle),
    );
};
