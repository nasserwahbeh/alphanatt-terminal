import { Sparkline } from '~/components/sparkline';
import { rampColor } from '../ramps';
import type { Miniature } from './board-previews';

const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 72;

const getPeak = (values: readonly (number | null)[]): number =>
    Math.max(...values.map((value) => Math.abs(value ?? 0))) || 1;

const SignedBars = ({ values, currentIndex }: Extract<Miniature, { kind: 'signed' }>) => {
    const peak = getPeak(values);
    const slot = VIEW_WIDTH / values.length;
    const middle = VIEW_HEIGHT / 2;

    return (
        <>
            <line x2={VIEW_WIDTH} y1={middle} y2={middle} className="stroke-aln-outline" />
            {values.map((value, position) => {
                const length = (Math.abs(value ?? 0) / peak) * middle;

                return (
                    <rect
                        key={position}
                        x={position * slot + 1}
                        y={(value ?? 0) < 0 ? middle : middle - length}
                        width={slot - 2}
                        height={length}
                        className={(value ?? 0) < 0 ? 'fill-aln-down' : 'fill-aln-up'}
                        opacity={currentIndex === null || currentIndex === position ? 1 : 0.4}
                    />
                );
            })}
        </>
    );
};

const DensityStrip = ({ values, markerShare }: Extract<Miniature, { kind: 'density' }>) => {
    const slot = VIEW_WIDTH / values.length;

    return (
        <>
            {values.map((value, position) => {
                const height = (value / 100) * VIEW_HEIGHT;

                return (
                    <rect
                        key={position}
                        x={position * slot}
                        y={VIEW_HEIGHT - height}
                        width={slot - 1}
                        height={height}
                        fill={rampColor(0.4 + value / 170)}
                    />
                );
            })}
            <line
                x1={markerShare * VIEW_WIDTH}
                x2={markerShare * VIEW_WIDTH}
                y2={VIEW_HEIGHT}
                className="stroke-aln-text"
                vectorEffect="non-scaling-stroke"
            />
        </>
    );
};

const HeatGrid = ({ rows }: Extract<Miniature, { kind: 'grid' }>) => {
    const values = rows.flat().filter((value) => value !== null);
    const lowest = Math.min(...values);
    const span = Math.max(...values) - lowest || 1;
    const cellHeight = VIEW_HEIGHT / rows.length;

    return rows.map((row, rowPosition) =>
        row.map((value, column) =>
            value === null ? null : (
                <rect
                    key={`${rowPosition}-${column}`}
                    x={(column * VIEW_WIDTH) / row.length}
                    y={rowPosition * cellHeight}
                    width={VIEW_WIDTH / row.length - 1}
                    height={cellHeight - 1}
                    fill={rampColor(0.2 + (0.8 * (value - lowest)) / span)}
                />
            ),
        ),
    );
};

/** Decorative picture of a chart's state. The reading beside it carries the meaning. */
export const BoardMiniature = ({ miniature }: { miniature: Miniature }) => {
    if (miniature.kind === 'line') {
        return (
            <Sparkline
                values={miniature.values}
                width={VIEW_WIDTH}
                height={VIEW_HEIGHT}
                isDirectional={miniature.isDirectional}
                className={
                    miniature.isDirectional ? 'size-full' : 'size-full text-aln-series-price'
                }
            />
        );
    }

    return (
        <svg
            aria-hidden
            viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`}
            preserveAspectRatio="none"
            className="size-full"
        >
            {miniature.kind === 'signed' && <SignedBars {...miniature} />}
            {miniature.kind === 'density' && <DensityStrip {...miniature} />}
            {miniature.kind === 'grid' && <HeatGrid {...miniature} />}
        </svg>
    );
};
