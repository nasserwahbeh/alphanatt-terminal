import { line } from 'd3-shape';
import { cn } from '~/cn';

interface SparklineProps {
    /** Readings, oldest first. */
    values: readonly number[];
    width: number;
    height: number;
    /** Colours the line by its net direction instead of neutral ink. */
    isDirectional?: boolean;
    className?: string;
}

const STROKE_INSET = 1;

/** Word-sized trend. Decorative: the figure beside it carries the reading. */
export const Sparkline = ({
    values,
    width,
    height,
    isDirectional = false,
    className,
}: SparklineProps) => {
    const first = values.at(0);
    const last = values.at(-1);

    if (first === undefined || last === undefined || values.length < 2) {
        return null;
    }

    const lowest = Math.min(...values);
    const span = Math.max(...values) - lowest || 1;
    const path = line<number>()
        .x((_value, position) => (position / (values.length - 1)) * width)
        .y((value) => STROKE_INSET + (1 - (value - lowest) / span) * (height - STROKE_INSET * 2))(
        values,
    );

    return (
        <svg
            aria-hidden
            viewBox={`0 0 ${width} ${height}`}
            width={width}
            height={height}
            preserveAspectRatio="none"
            className={cn(
                'text-aln-text-muted',
                isDirectional && (last >= first ? 'text-aln-up' : 'text-aln-down'),
                className,
            )}
        >
            <path
                d={path ?? ''}
                fill="none"
                stroke="currentColor"
                strokeWidth={1.5}
                strokeLinejoin="round"
                vectorEffect="non-scaling-stroke"
            />
        </svg>
    );
};
