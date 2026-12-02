import type { ISeriesPrimitive } from 'lightweight-charts';
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import type { KeyboardEvent, ReactNode } from 'react';
import { cn } from '~/cn';
import { formatChartTime } from '../chart-time';
import { describePane, PlotLegend } from './plot-legend';
import type { PlotPane, TimeWindow } from './plot-spec';
import type { PlotCursor, TimeSeriesPlot } from './time-series-plot';

const FAST_STEP = 10;

/**
 * The drawing library alone would push chart routes past their bundle budget, and the server
 * never draws. Loading starts with this module, not after hydration.
 */
const plotModule = typeof document === 'undefined' ? null : import('./time-series-plot');

interface TimeSeriesChartProps {
    /** What the chart shows, read by assistive technology. */
    label: string;
    panes: readonly PlotPane[];
    /** Window shown first and whenever it or the subject in `label` changes. `null` shows all history. */
    window: TimeWindow | null;
    isIntraday?: boolean;
    rightOffsetBars?: number;
    /** Custom drawing attached to the first series. Keep its identity stable. */
    drawing?: ISeriesPrimitive;
    /** Called when panning approaches the oldest loaded point. */
    onReachStart?: () => void;
    onCursorChange?: (cursor: PlotCursor | null) => void;
    /** Extra text beside the first pane's legend. */
    readout?: ReactNode;
    className?: string;
}

const getLastTime = (panes: readonly PlotPane[]): number => {
    const series = panes[0]?.series[0];
    const last = series?.kind === 'candles' ? series.candles.at(-1) : series?.points.at(-1);

    return last?.time ?? 0;
};

/** What cannot change without a new plot: the panes, and the first series each one is built on. */
const describeStructure = (panes: readonly PlotPane[]): string =>
    panes.map((pane) => `${pane.key}:${pane.series[0]?.key ?? ''}`).join('/');

/** Stacked panes sharing one time axis, a crosshair and a keyboard cursor. */
export const TimeSeriesChart = ({
    label,
    panes,
    window,
    isIntraday = false,
    rightOffsetBars,
    drawing,
    onReachStart,
    onCursorChange,
    readout,
    className,
}: TimeSeriesChartProps) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const legendsRef = useRef<HTMLDivElement>(null);
    const plotRef = useRef<TimeSeriesPlot | null>(null);
    const [Plot, setPlot] = useState<typeof TimeSeriesPlot | null>(null);
    const [loadError, setLoadError] = useState<Error | null>(null);
    const [hoveredTime, setHoveredTime] = useState<number | null>(null);
    const [paneTops, setPaneTops] = useState<number[]>([]);

    const structure = describeStructure(panes);
    const lastTime = getLastTime(panes);
    const time = hoveredTime ?? lastTime;
    const windowFrom = window?.from ?? null;

    const changeCursor = useEffectEvent((cursor: PlotCursor | null) => {
        setHoveredTime(cursor?.time ?? null);
        onCursorChange?.(cursor);
    });

    const reachStart = useEffectEvent(() => {
        onReachStart?.();
    });

    const mountPlot = useEffectEvent((PlotClass: typeof TimeSeriesPlot, container: HTMLElement) => {
        const created = new PlotClass(container, panes, {
            isIntraday,
            ...(rightOffsetBars !== undefined && { rightOffsetBars }),
            onCursorChange: (cursor) => {
                changeCursor(cursor);
            },
            onPaneLayout: setPaneTops,
            measureLegends: () =>
                Array.from(
                    legendsRef.current?.children ?? [],
                    (legend) => legend.getBoundingClientRect().height,
                ),
            onReachStart: () => {
                reachStart();
            },
        });
        const firstSeries = panes[0]?.series[0];

        if (drawing && firstSeries) {
            created.attach(firstSeries.key, drawing);
        }

        return created;
    });

    const showWindow = useEffectEvent(() => {
        plotRef.current?.showWindow(window);
    });

    useEffect(() => {
        plotModule
            ?.then((loaded) => {
                setPlot(() => loaded.TimeSeriesPlot);
            })
            .catch((error: unknown) => {
                setLoadError(error instanceof Error ? error : new Error('Chart failed to load'));
            });
    }, []);

    // Mounting comes first, so the effects below reach the new plot in the commit that replaced it.
    useEffect(() => {
        const container = containerRef.current;

        if (!Plot || !container) {
            return;
        }

        const plot = mountPlot(Plot, container);
        const observer = new ResizeObserver(() => {
            plot.fitLegends();
        });

        for (const legend of legendsRef.current?.children ?? []) {
            observer.observe(legend);
        }

        plotRef.current = plot;

        return () => {
            observer.disconnect();
            plotRef.current = null;
            plot.remove();
        };
    }, [Plot, structure, drawing]);

    useEffect(() => {
        plotRef.current?.update(panes);
    }, [Plot, structure, drawing, panes]);

    useEffect(() => {
        showWindow();
    }, [Plot, structure, drawing, windowFrom, label]);

    if (loadError) {
        throw loadError;
    }

    const onKeyDown = (event: KeyboardEvent) => {
        const step = event.shiftKey ? FAST_STEP : 1;
        const actions: Record<string, () => void> = {
            ArrowLeft: () => plotRef.current?.moveCursor(-step),
            ArrowRight: () => plotRef.current?.moveCursor(step),
            '+': () => plotRef.current?.zoom(1),
            '=': () => plotRef.current?.zoom(1),
            '-': () => plotRef.current?.zoom(-1),
            Escape: () => plotRef.current?.clearCursor(),
        };
        const action = actions[event.key];

        if (action) {
            event.preventDefault();
            action();
        }
    };

    return (
        <div className={cn('relative size-full min-h-0', className)}>
            <div ref={containerRef} className="aln-plot isolate size-full touch-pan-y" />
            <div
                role="slider"
                tabIndex={0}
                aria-label={label}
                aria-valuemin={0}
                aria-valuemax={lastTime}
                aria-valuenow={time}
                aria-valuetext={[
                    formatChartTime(time, isIntraday),
                    ...panes.map((pane) => describePane(pane, time)),
                ].join('. ')}
                onKeyDown={onKeyDown}
                className="pointer-events-none absolute inset-0 -outline-offset-2"
            />
            <div ref={legendsRef}>
                {panes.map((pane, paneIndex) => (
                    <div
                        key={pane.key}
                        className={cn(
                            'pointer-events-none absolute start-0 end-16 flex flex-wrap gap-x-4 gap-y-1 px-4 pt-2',
                            paneTops[paneIndex] === undefined && 'invisible',
                        )}
                        style={{ top: paneTops[paneIndex] }}
                    >
                        {paneIndex === 0 && (
                            <p
                                data-numeric
                                className="text-aln-footnote font-medium text-aln-text-secondary"
                            >
                                {formatChartTime(time, isIntraday)}
                            </p>
                        )}
                        <PlotLegend pane={pane} time={time} />
                        {paneIndex === 0 && readout && (
                            <p data-numeric className="text-aln-footnote">
                                {readout}
                            </p>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
};
