import { line } from 'd3-shape';
import { useState } from 'react';
import type { KeyboardEvent, PointerEvent } from 'react';
import { cssColor } from './palette';
import type { ChartColor } from './palette';
import { createPlotScale, getRoundAxis } from './plot-scale';
import type { ScaleKind } from './plot-scale';
import { Swatch } from './swatch';
import { useElementSize } from './use-element-size';

const MARGIN = { end: 56, bottom: 28, start: 16 };
const MIN_TOP_MARGIN = 40;
const LEGEND_CLEARANCE = 24;
const PIXELS_PER_Y_TICK = 48;
const MARKER_RADIUS = 4;

interface LinePlotPoint {
    x: number;
    y: number;
}

export interface LinePlotSeries {
    key: string;
    label: string;
    color: ChartColor;
    points: readonly LinePlotPoint[];
    /** Thin dashed line for a reference such as a fitted trend. */
    isReference?: boolean;
    /** Marks every observation, for sparse series. */
    hasMarkers?: boolean;
}

interface PlotAxis {
    scale: ScaleKind;
    format: (value: number) => string;
}

interface LinePlotProps {
    /** What the plot shows, read by assistive technology. */
    label: string;
    series: readonly LinePlotSeries[];
    /** Ticks are explicit because round ages and expiries are not round decimals. */
    xAxis: PlotAxis & { ticks: readonly number[] };
    yAxis: PlotAxis;
    /** Names the hovered x position in the readout. */
    formatPosition: (x: number) => string;
    /** Formats readings in full. Defaults to the axis format. */
    formatValue?: (value: number) => string;
}

const getExtent = (values: readonly number[]): [number, number] =>
    values.reduce<[number, number]>(
        ([lowest, highest], value) => [Math.min(lowest, value), Math.max(highest, value)],
        [Infinity, -Infinity],
    );

const findNearest = (points: readonly LinePlotPoint[], x: number): LinePlotPoint | undefined =>
    points.reduce<LinePlotPoint | undefined>(
        (nearest, point) =>
            !nearest || Math.abs(point.x - x) < Math.abs(nearest.x - x) ? point : nearest,
        undefined,
    );

/** Line plot whose horizontal axis is a quantity other than calendar time. */
export const LinePlot = ({
    label,
    series,
    xAxis,
    yAxis,
    formatPosition,
    formatValue = yAxis.format,
}: LinePlotProps) => {
    const [ref, { width, height }] = useElementSize<HTMLDivElement>();
    const [legendRef, { height: legendHeight }] = useElementSize<HTMLUListElement>();
    const [hoveredX, setHoveredX] = useState<number | null>(null);

    const plotWidth = Math.max(0, width - MARGIN.start - MARGIN.end);
    const marginTop = Math.max(MIN_TOP_MARGIN, legendHeight + LEGEND_CLEARANCE);
    const plotHeight = Math.max(0, height - marginTop - MARGIN.bottom);
    const points = series.flatMap((entry) => entry.points);
    const [xMin, xMax] = getExtent(points.map((point) => point.x));
    const [yMin, yMax] = getExtent(points.map((point) => point.y));
    const yAxisShape = getRoundAxis(yAxis.scale, [yMin, yMax], plotHeight / PIXELS_PER_Y_TICK);
    const scaleX = createPlotScale(
        xAxis.scale,
        [xMin, xMax],
        [MARGIN.start, MARGIN.start + plotWidth],
    );
    const scaleY = createPlotScale(yAxis.scale, yAxisShape.domain, [
        marginTop + plotHeight,
        marginTop,
    ]);
    const xTicks = xAxis.ticks.filter((tick) => tick >= xMin && tick <= xMax);
    const yTicks = yAxisShape.ticks;
    const drawLine = line<LinePlotPoint>()
        .x((point) => scaleX.toPixel(point.x))
        .y((point) => scaleY.toPixel(point.y));

    const [primary] = series;
    const cursor = primary && findNearest(primary.points, hoveredX ?? xMax);
    const cursorIndex = cursor ? (primary?.points.indexOf(cursor) ?? 0) : 0;

    const readPointer = (event: PointerEvent<HTMLDivElement>) => {
        const bounds = event.currentTarget.getBoundingClientRect();

        setHoveredX(scaleX.toValue(event.clientX - bounds.left));
    };

    const onKeyDown = (event: KeyboardEvent) => {
        const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
        const next = step && primary?.points[cursorIndex + step];

        if (next) {
            event.preventDefault();
            setHoveredX(next.x);
        }
    };

    const readout = series.map((entry) => ({
        ...entry,
        value: cursor ? findNearest(entry.points, cursor.x)?.y : undefined,
    }));

    return (
        <div
            ref={ref}
            role="slider"
            tabIndex={0}
            aria-label={label}
            aria-valuemin={0}
            aria-valuemax={Math.max(0, (primary?.points.length ?? 1) - 1)}
            aria-valuenow={cursorIndex}
            aria-valuetext={[
                cursor ? formatPosition(cursor.x) : '',
                ...readout.map((entry) =>
                    entry.value === undefined ? '' : `${entry.label} ${formatValue(entry.value)}`,
                ),
            ].join(', ')}
            onPointerDown={readPointer}
            onPointerMove={readPointer}
            onPointerLeave={(event) => {
                // A finger leaves as soon as it lifts. The reading it picked stays.
                if (event.pointerType !== 'touch') {
                    setHoveredX(null);
                }
            }}
            onKeyDown={onKeyDown}
            className="relative size-full min-h-0 touch-pan-y -outline-offset-2"
        >
            <ul
                ref={legendRef}
                data-numeric
                className="pointer-events-none absolute start-4 end-4 top-2 flex flex-wrap gap-x-4 gap-y-1 text-aln-footnote text-aln-text-muted"
            >
                <li className="font-medium text-aln-text-secondary">
                    {cursor && formatPosition(cursor.x)}
                </li>
                {readout.map((entry) => (
                    <li key={entry.key} className="flex items-center gap-2">
                        <Swatch color={entry.color} isDashed={entry.isReference === true} />
                        {entry.label}
                        <span className="font-medium text-aln-text">
                            {entry.value === undefined ? '–' : formatValue(entry.value)}
                        </span>
                    </li>
                ))}
            </ul>

            {plotWidth > 0 && plotHeight > 0 && (
                <svg aria-hidden width={width} height={height} className="absolute inset-0">
                    <g className="stroke-aln-line">
                        {yTicks.map((tick) => (
                            <line
                                key={tick}
                                x1={MARGIN.start}
                                x2={MARGIN.start + plotWidth}
                                y1={scaleY.toPixel(tick)}
                                y2={scaleY.toPixel(tick)}
                            />
                        ))}
                    </g>
                    <g data-numeric className="fill-aln-text-muted text-aln-caption">
                        {yTicks.map((tick) => (
                            <text
                                key={tick}
                                x={MARGIN.start + plotWidth + 8}
                                y={scaleY.toPixel(tick)}
                                dominantBaseline="middle"
                            >
                                {yAxis.format(tick)}
                            </text>
                        ))}
                        {xTicks.map((tick) => (
                            <text
                                key={tick}
                                x={scaleX.toPixel(tick)}
                                y={height - 10}
                                textAnchor={tick === xMin ? 'start' : 'middle'}
                            >
                                {xAxis.format(tick)}
                            </text>
                        ))}
                    </g>

                    {cursor && hoveredX !== null && (
                        <line
                            x1={scaleX.toPixel(cursor.x)}
                            x2={scaleX.toPixel(cursor.x)}
                            y1={marginTop}
                            y2={marginTop + plotHeight}
                            className="stroke-aln-outline"
                            strokeDasharray="4 4"
                        />
                    )}

                    {series.map((entry) => (
                        <path
                            key={entry.key}
                            d={drawLine(entry.points) ?? ''}
                            fill="none"
                            stroke={cssColor(entry.color)}
                            strokeWidth={entry.isReference ? 1 : 2}
                            strokeDasharray={entry.isReference ? '5 4' : undefined}
                            strokeLinejoin="round"
                            strokeLinecap="round"
                        />
                    ))}

                    {series.map((entry) => {
                        const cursorPoint =
                            cursor && hoveredX !== null
                                ? findNearest(entry.points, cursor.x)
                                : undefined;
                        const marked = entry.hasMarkers ? entry.points : [];

                        return [...marked, ...(cursorPoint ? [cursorPoint] : [])].map(
                            (point, position) => (
                                <circle
                                    key={`${entry.key}-${position}-${point.x}`}
                                    cx={scaleX.toPixel(point.x)}
                                    cy={scaleY.toPixel(point.y)}
                                    r={MARKER_RADIUS}
                                    fill={cssColor(entry.color)}
                                    className="stroke-aln-canvas"
                                    strokeWidth={2}
                                />
                            ),
                        );
                    })}
                </svg>
            )}
        </div>
    );
};
