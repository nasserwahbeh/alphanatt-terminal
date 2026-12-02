import { cssColor } from '../palette';
import type { ChartColor } from '../palette';
import { Swatch } from '../swatch';
import type { PlotCandle, PlotPane, PlotSeries } from './plot-spec';

interface PlotLegendProps {
    pane: PlotPane;
    /** Time under the crosshair, or the latest time. */
    time: number;
}

/** Latest item at or before `time`, for series whose last point trails the others. */
const findAt = <Item extends { time: number }>(
    items: readonly Item[],
    time: number,
): Item | undefined => {
    let low = 0;
    let high = items.length - 1;

    while (low <= high) {
        const middle = (low + high) >> 1;
        const item = items[middle];

        if (item && item.time <= time) {
            low = middle + 1;
        } else {
            high = middle - 1;
        }
    }

    return items[high];
};

const CandleValues = ({
    candle,
    formatValue,
}: {
    candle: PlotCandle;
    formatValue: (value: number) => string;
}) => {
    const isUp = candle.close >= candle.open;

    return (
        <>
            {(['open', 'high', 'low', 'close'] as const).map((field) => (
                <span key={field} className="inline-flex gap-1">
                    <span className="uppercase">{field.charAt(0)}</span>
                    <span className={isUp ? 'text-aln-up' : 'text-aln-down'}>
                        {formatValue(candle[field])}
                    </span>
                </span>
            ))}
        </>
    );
};

const getSwatchColor = (series: PlotSeries, time: number): ChartColor => {
    if (series.kind === 'candles') {
        return 'price';
    }

    const point = findAt(series.points, time);

    if (series.kind === 'baseline') {
        return (point?.value ?? series.base) >= series.base ? 'up' : 'down';
    }

    return point?.color ?? series.color;
};

/** One-line text of every reading in a pane, for assistive technology. */
export const describePane = (pane: PlotPane, time: number): string =>
    pane.series
        .map((series) => {
            const value =
                series.kind === 'candles'
                    ? findAt(series.candles, time)?.close
                    : findAt(series.points, time)?.value;

            return value === undefined
                ? `${series.label} not available`
                : `${series.label} ${pane.formatValue(value)}`;
        })
        .join(', ');

/** Names a pane's series and reads out their values under the crosshair. Wraps with its siblings. */
export const PlotLegend = ({ pane, time }: PlotLegendProps) => (
    <ul data-numeric className="contents text-aln-footnote text-aln-text-muted">
        {pane.series.map((series) => {
            if (series.kind === 'candles') {
                const candle = findAt(series.candles, time);

                return (
                    <li key={series.key} className="flex flex-wrap items-center gap-x-2">
                        {candle && <CandleValues candle={candle} formatValue={pane.formatValue} />}
                    </li>
                );
            }

            const point = findAt(series.points, time);

            return (
                <li key={series.key} className="flex items-center gap-2">
                    <Swatch
                        color={getSwatchColor(series, time)}
                        isDashed={series.kind === 'line' && series.isReference === true}
                    />
                    <span>{series.label}</span>
                    <span className="font-medium text-aln-text">
                        {point ? pane.formatValue(point.value) : '–'}
                    </span>
                </li>
            );
        })}
        {pane.bands?.map((band) => {
            const point = findAt(band.points, time);

            return (
                <li key={band.key} className="flex items-center gap-2">
                    <span
                        aria-hidden
                        className="h-2 w-3 opacity-30"
                        style={{ backgroundColor: cssColor(band.color) }}
                    />
                    <span>{band.label}</span>
                    <span className="font-medium text-aln-text">
                        {point
                            ? `${pane.formatValue(point.low)} – ${pane.formatValue(point.high)}`
                            : '–'}
                    </span>
                </li>
            );
        })}
        {pane.levels?.map((level) => (
            <li key={level.label} className="flex items-center gap-2">
                <Swatch color={level.color} isDashed />
                <span>{level.label}</span>
                <span>{pane.formatValue(level.value)}</span>
            </li>
        ))}
    </ul>
);
