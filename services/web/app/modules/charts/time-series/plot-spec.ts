import type { ChartColor } from '../palette';

export interface PlotPoint {
    /** Unix seconds. */
    time: number;
    value: number;
    /** Overrides the series colour from this point on. */
    color?: ChartColor;
}

export interface PlotCandle {
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
}

interface SeriesIdentity {
    key: string;
    label: string;
}

export interface ValueSeries extends SeriesIdentity {
    kind: 'line' | 'area' | 'histogram';
    color: ChartColor;
    points: readonly PlotPoint[];
    /** Draws a thin dashed line for a reference series such as a trend. */
    isReference?: boolean;
    /** Halves the line weight, for overlays on candles. */
    isThin?: boolean;
}

/** Oscillator filled with the up colour above `base` and the down colour below it. */
export interface BaselineSeries extends SeriesIdentity {
    kind: 'baseline';
    base: number;
    points: readonly PlotPoint[];
}

export interface CandleSeries extends SeriesIdentity {
    kind: 'candles';
    candles: readonly PlotCandle[];
}

export type PlotSeries = ValueSeries | BaselineSeries | CandleSeries;

export interface PlotBand extends SeriesIdentity {
    color: ChartColor;
    points: readonly { time: number; low: number; high: number }[];
}

/** Dashed threshold. The legend names it, so no text sits on the readings. */
export interface PlotLevel {
    value: number;
    label: string;
    color: ChartColor;
}

/** Horizontal area between two values, for oversold or overbought territory. */
export interface PlotZone {
    from: number;
    to: number;
    color: ChartColor;
}

export interface PlotPane {
    key: string;
    /** Share of the plot height relative to the other panes. */
    weight: number;
    series: readonly PlotSeries[];
    formatValue: (value: number) => string;
    /** Labels the whole axis at once. Defaults to `formatValue` for each tick. */
    formatTicks?: (values: readonly number[]) => string[];
    isLogarithmic?: boolean;
    /** Fixed value axis. Defaults to fitting what is visible. */
    domain?: readonly [number, number];
    bands?: readonly PlotBand[];
    levels?: readonly PlotLevel[];
    zones?: readonly PlotZone[];
}

export interface TimeWindow {
    from: number;
    to: number;
}
