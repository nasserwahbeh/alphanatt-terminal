import {
    AreaSeries,
    BaselineSeries as BaselineDefinition,
    CandlestickSeries,
    ColorType,
    createChart,
    CrosshairMode,
    HistogramSeries,
    LineSeries,
    LineStyle,
    LineType,
    PriceScaleMode,
} from 'lightweight-charts';
import type {
    AutoscaleInfo,
    IChartApi,
    ISeriesApi,
    ISeriesPrimitive,
    SeriesType,
    Time,
} from 'lightweight-charts';
import { formatChartTime } from '../chart-time';
import { resolveColor } from '../palette';
import { Backdrop } from './backdrop';
import { toChartTime } from './chart-time-value';
import type { PlotPane, PlotSeries, TimeWindow } from './plot-spec';

const AREA_TOP_OPACITY = 0.22;
const HISTOGRAM_OPACITY = 0.55;
const START_THRESHOLD_BARS = 30;
const ZOOM_FACTOR = 0.8;
const RIGHT_OFFSET_BARS = 4;
const AXIS_FONT_SIZE = 11;
const AXIS_MIN_WIDTH = 64;
const LEGEND_GAP = 4;
const MAX_LEGEND_SHARE = 0.5;
const BOTTOM_MARGIN = 0.08;

/** Where the crosshair is. `price` is read off the first pane's axis. */
export interface PlotCursor {
    time: number;
    price: number | null;
}

export interface PlotOptions {
    isIntraday: boolean;
    /** Bars of empty space after the last point. */
    rightOffsetBars?: number;
    onCursorChange: (cursor: PlotCursor | null) => void;
    onPaneLayout: (paneTops: number[]) => void;
    /** Current height of each pane's legend, in pane order. */
    measureLegends: () => number[];
    onReachStart: () => void;
}

const getTimes = (series: PlotSeries): number[] =>
    series.kind === 'candles'
        ? series.candles.map((candle) => candle.time)
        : series.points.map((point) => point.time);

/** Owns one lightweight-charts instance and keeps it in step with a declarative spec. */
export class TimeSeriesPlot {
    readonly #chart: IChartApi;
    readonly #container: HTMLElement;
    readonly #options: PlotOptions;
    readonly #seriesByKey = new Map<string, ISeriesApi<SeriesType>>();
    readonly #backdrops = new Map<string, Backdrop>();
    readonly #resizeObserver: ResizeObserver;
    readonly #observedPanes = new WeakSet<HTMLElement>();
    #panes: readonly PlotPane[] = [];
    #times: number[] = [];
    #legendHeights: number[] = [];
    #cursor: number | null = null;

    constructor(container: HTMLElement, panes: readonly PlotPane[], options: PlotOptions) {
        this.#container = container;
        this.#options = options;
        this.#chart = createChart(container, {
            autoSize: true,
            layout: {
                background: { type: ColorType.Solid, color: 'transparent' },
                textColor: resolveColor('textMuted'),
                fontFamily: getComputedStyle(container).fontFamily,
                fontSize: AXIS_FONT_SIZE,
                panes: {
                    separatorColor: resolveColor('line'),
                    separatorHoverColor: resolveColor('outline', 0.4),
                },
            },
            localization: {
                locale: 'en-US',
                timeFormatter: (time: Time) =>
                    typeof time === 'number' ? formatChartTime(time, options.isIntraday) : '',
            },
            grid: {
                vertLines: { color: resolveColor('line', 0.45) },
                horzLines: { color: resolveColor('line', 0.45) },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: {
                    color: resolveColor('outline'),
                    labelBackgroundColor: resolveColor('overlay'),
                },
                horzLine: {
                    color: resolveColor('outline'),
                    labelBackgroundColor: resolveColor('overlay'),
                },
            },
            rightPriceScale: {
                borderVisible: false,
                minimumWidth: AXIS_MIN_WIDTH,
                entireTextOnly: true,
            },
            timeScale: {
                borderColor: resolveColor('line'),
                timeVisible: options.isIntraday,
                secondsVisible: false,
                minBarSpacing: 0.1,
                rightOffset: options.rightOffsetBars ?? RIGHT_OFFSET_BARS,
            },
            // A vertical swipe belongs to the page, which is taller than the plot on a phone.
            handleScroll: { vertTouchDrag: false },
            kineticScroll: { mouse: true, touch: true },
        });

        panes.forEach((pane, paneIndex) => {
            this.#addPane(pane, paneIndex);
        });

        this.#chart.subscribeCrosshairMove(({ time, point, paneIndex }) => {
            if (typeof time !== 'number') {
                options.onCursorChange(null);

                return;
            }

            const [firstSeries] = this.#seriesByKey.values();

            this.#cursor = this.#times.indexOf(time);
            options.onCursorChange({
                time,
                price:
                    point && firstSeries && (paneIndex ?? 0) === 0
                        ? firstSeries.coordinateToPrice(point.y)
                        : null,
            });
        });

        this.#chart.timeScale().subscribeVisibleLogicalRangeChange((range) => {
            if (range && range.from < START_THRESHOLD_BARS && this.#times.length > 0) {
                options.onReachStart();
            }
        });

        this.#resizeObserver = new ResizeObserver(() => {
            this.#legendHeights = [];
            this.fitLegends();
            this.#reportPaneLayout();
        });
        this.#resizeObserver.observe(container);

        for (const element of container.querySelectorAll('table')) {
            element.setAttribute('role', 'presentation');
        }
    }

    /** Replaces the readings, adding and removing overlays, without moving the view. */
    update(panes: readonly PlotPane[]): void {
        this.#panes = panes;
        this.#times = [...new Set(panes.flatMap((pane) => pane.series.flatMap(getTimes)))].sort(
            (left, right) => left - right,
        );

        this.#removeMissingSeries(panes);

        panes.forEach((pane, paneIndex) => {
            for (const series of pane.series) {
                if (!this.#seriesByKey.has(series.key)) {
                    this.#seriesByKey.set(series.key, this.#createSeries(series, pane, paneIndex));
                }

                this.#writeSeries(series);
            }

            this.#backdrops.get(pane.key)?.update(pane);
        });

        this.#applyScales();
    }

    /** Keeps readings clear of the legends. Only a resize gives the space back, so hovering never shifts the plot. */
    fitLegends(): void {
        const heights = this.#options
            .measureLegends()
            .map((height, pane) => Math.max(height, this.#legendHeights[pane] ?? 0));

        if (heights.some((height, pane) => height !== this.#legendHeights[pane])) {
            this.#legendHeights = heights;
            this.#applyScales();
        }
    }

    /** Shows a time window, or everything when it is `null`. */
    showWindow(window: TimeWindow | null): void {
        const timeScale = this.#chart.timeScale();
        const first = this.#times.at(0);

        if (!window || first === undefined || window.from <= first) {
            timeScale.fitContent();

            return;
        }

        const fromIndex = this.#times.findIndex((time) => time >= window.from);

        timeScale.setVisibleLogicalRange({
            from: fromIndex,
            to:
                this.#times.length -
                1 +
                (this.#options.rightOffsetBars ??
                    Math.max(1, (this.#times.length - fromIndex) * 0.02)),
        });
    }

    /** Moves the crosshair by whole bars, starting from the latest one. */
    moveCursor(step: number): void {
        const lastIndex = this.#times.length - 1;
        const start = this.#cursor ?? lastIndex + (step > 0 ? -step : 0);
        const index = Math.min(lastIndex, Math.max(0, start + step));
        const time = this.#times[index];
        const series = this.#seriesByKey.values().next().value;
        const pane = this.#panes[0];

        if (time === undefined || !series || !pane) {
            return;
        }

        const visible = this.#chart.timeScale().getVisibleLogicalRange();

        if (visible && (index < visible.from || index > visible.to)) {
            const shift = index < visible.from ? index - visible.from : index - visible.to;

            this.#chart
                .timeScale()
                .setVisibleLogicalRange({ from: visible.from + shift, to: visible.to + shift });
        }

        this.#cursor = index;
        this.#chart.setCrosshairPosition(this.#readValue(pane, time), toChartTime(time), series);
        this.#options.onCursorChange({ time, price: this.#readValue(pane, time) });
    }

    /** Magnifies around the trailing edge. Positive zooms in. */
    zoom(direction: 1 | -1): void {
        const timeScale = this.#chart.timeScale();
        const visible = timeScale.getVisibleLogicalRange();

        if (!visible) {
            return;
        }

        const span = visible.to - visible.from;
        const nextSpan = direction === 1 ? span * ZOOM_FACTOR : span / ZOOM_FACTOR;

        timeScale.setVisibleLogicalRange({ from: visible.to - nextSpan, to: visible.to });
    }

    clearCursor(): void {
        this.#cursor = null;
        this.#chart.clearCrosshairPosition();
        this.#options.onCursorChange(null);
    }

    /** Attaches a custom drawing to a series. */
    attach(seriesKey: string, primitive: ISeriesPrimitive): void {
        this.#seriesByKey.get(seriesKey)?.attachPrimitive(primitive);
    }

    remove(): void {
        this.#resizeObserver.disconnect();
        this.#chart.remove();
    }

    #addPane(pane: PlotPane, paneIndex: number): void {
        for (const series of pane.series) {
            this.#seriesByKey.set(series.key, this.#createSeries(series, pane, paneIndex));
        }

        const host = this.#seriesByKey.get(pane.series[0]?.key ?? '');

        if (host) {
            const backdrop = new Backdrop();

            host.attachPrimitive(backdrop);
            this.#backdrops.set(pane.key, backdrop);
        }

        this.#chart.panes()[paneIndex]?.setStretchFactor(pane.weight);
    }

    #createSeries(series: PlotSeries, pane: PlotPane, paneIndex: number): ISeriesApi<SeriesType> {
        const { domain } = pane;
        const shared = {
            lastValueVisible: !('isReference' in series && series.isReference),
            priceLineVisible: false,
            priceFormat: {
                type: 'custom' as const,
                formatter: (value: number) =>
                    domain && (value < domain[0] || value > domain[1])
                        ? ''
                        : pane.formatValue(value),
                ...(pane.formatTicks && { tickmarksFormatter: pane.formatTicks }),
                minMove: 1e-8,
            },
            ...(domain && {
                autoscaleInfoProvider: (): AutoscaleInfo => ({
                    priceRange: { minValue: domain[0], maxValue: domain[1] },
                }),
            }),
        };

        if (series.kind === 'candles') {
            return this.#chart.addSeries(
                CandlestickSeries,
                {
                    ...shared,
                    upColor: resolveColor('up'),
                    downColor: resolveColor('down'),
                    wickUpColor: resolveColor('up'),
                    wickDownColor: resolveColor('down'),
                    borderVisible: false,
                },
                paneIndex,
            );
        }

        if (series.kind === 'baseline') {
            return this.#chart.addSeries(
                BaselineDefinition,
                {
                    ...shared,
                    baseValue: { type: 'price', price: series.base },
                    lineWidth: 2,
                    topLineColor: resolveColor('up'),
                    topFillColor1: resolveColor('up', 0.24),
                    topFillColor2: resolveColor('up', 0.04),
                    bottomLineColor: resolveColor('down'),
                    bottomFillColor1: resolveColor('down', 0.04),
                    bottomFillColor2: resolveColor('down', 0.24),
                },
                paneIndex,
            );
        }

        if (series.kind === 'histogram') {
            return this.#chart.addSeries(
                HistogramSeries,
                { ...shared, color: resolveColor(series.color, HISTOGRAM_OPACITY) },
                paneIndex,
            );
        }

        if (series.kind === 'area') {
            return this.#chart.addSeries(
                AreaSeries,
                {
                    ...shared,
                    lineWidth: 2,
                    lineColor: resolveColor(series.color),
                    topColor: resolveColor(series.color, AREA_TOP_OPACITY),
                    bottomColor: resolveColor(series.color, 0),
                },
                paneIndex,
            );
        }

        return this.#chart.addSeries(
            LineSeries,
            {
                ...shared,
                lineWidth: series.isReference || series.isThin ? 1 : 2,
                lineStyle: series.isReference ? LineStyle.Dashed : LineStyle.Solid,
                lineType: LineType.Simple,
                color: resolveColor(series.color),
                crosshairMarkerBorderColor: resolveColor('canvas'),
                crosshairMarkerBorderWidth: 2,
            },
            paneIndex,
        );
    }

    #removeMissingSeries(panes: readonly PlotPane[]): void {
        const keys = new Set(panes.flatMap((pane) => pane.series.map((series) => series.key)));

        for (const [key, series] of this.#seriesByKey) {
            if (!keys.has(key)) {
                this.#chart.removeSeries(series);
                this.#seriesByKey.delete(key);
            }
        }
    }

    #writeSeries(series: PlotSeries): void {
        const chartSeries = this.#seriesByKey.get(series.key);

        if (series.kind === 'candles') {
            chartSeries?.setData(
                series.candles.map((candle) => ({ ...candle, time: toChartTime(candle.time) })),
            );

            return;
        }

        const opacity = series.kind === 'histogram' ? HISTOGRAM_OPACITY : 1;

        chartSeries?.setData(
            series.points.map((point) => ({
                time: toChartTime(point.time),
                value: point.value,
                ...(point.color && { color: resolveColor(point.color, opacity) }),
            })),
        );
    }

    #applyScales(): void {
        this.#panes.forEach((pane, paneIndex) => {
            const paneHeight = this.#chart.panes()[paneIndex]?.getHeight() ?? 0;
            const legendHeight = (this.#legendHeights[paneIndex] ?? 0) + LEGEND_GAP;

            this.#seriesByKey
                .get(pane.series[0]?.key ?? '')
                ?.priceScale()
                .applyOptions({
                    mode: pane.isLogarithmic ? PriceScaleMode.Logarithmic : PriceScaleMode.Normal,
                    scaleMargins: {
                        top: Math.min(MAX_LEGEND_SHARE, legendHeight / Math.max(1, paneHeight)),
                        bottom: BOTTOM_MARGIN,
                    },
                });
        });
    }

    #readValue(pane: PlotPane, time: number): number {
        const [series] = pane.series;

        if (!series) {
            return 0;
        }

        if (series.kind === 'candles') {
            return series.candles.find((candle) => candle.time === time)?.close ?? 0;
        }

        return series.points.find((point) => point.time === time)?.value ?? 0;
    }

    #reportPaneLayout(): void {
        const originTop = this.#container.getBoundingClientRect().top;
        const elements = this.#chart.panes().map((pane) => pane.getHTMLElement());

        // Panes exist only after the first paint, and dragging a separator resizes them alone.
        for (const element of elements) {
            if (element && !this.#observedPanes.has(element)) {
                this.#observedPanes.add(element);
                this.#resizeObserver.observe(element);
            }
        }

        this.#options.onPaneLayout(
            elements.map(
                (element) => (element?.getBoundingClientRect().top ?? originTop) - originTop,
            ),
        );
    }
}
