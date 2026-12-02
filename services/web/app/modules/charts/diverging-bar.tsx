import { cn } from '~/cn';
import { formatSigned } from '~/format';
import { cssColor } from './palette';
import type { ChartColor } from './palette';

const DIRECTION_POLES = { negative: 'down', positive: 'up' } as const;

interface DivergingBarProps {
    label: string;
    value: number;
    /** Magnitude that fills half of the track. */
    extent: number;
    /** Text at the trailing edge. Defaults to the signed value. */
    valueText?: string;
    detail?: string;
    /** Colours of the two sides. Defaults to down and up. */
    poles?: { negative: ChartColor; positive: ChartColor };
}

/** Labelled bar growing left or right of a shared centre line. */
export const DivergingBar = ({
    label,
    value,
    extent,
    valueText = formatSigned(value),
    detail,
    poles = DIRECTION_POLES,
}: DivergingBarProps) => {
    const share = Math.min(1, Math.abs(value) / extent);

    return (
        <li className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1">
            <span className="truncate text-aln-text-secondary">{label}</span>
            <span data-numeric className="text-end font-medium">
                {valueText}
            </span>
            <span aria-hidden className="relative col-span-2 h-1 rounded-aln-pill bg-aln-raised">
                <span className="absolute inset-y-0 start-1/2 w-px bg-aln-outline" />
                <span
                    className={cn(
                        'absolute inset-y-0 w-1/2 rounded-aln-pill transition-transform duration-300 ease-aln-spring',
                        value < 0 ? 'start-0 origin-right' : 'start-1/2 origin-left',
                    )}
                    style={{
                        transform: `scaleX(${share})`,
                        backgroundColor: cssColor(value < 0 ? poles.negative : poles.positive),
                    }}
                />
            </span>
            {detail && (
                <span data-numeric className="col-span-2 text-aln-footnote text-aln-text-muted">
                    {detail}
                </span>
            )}
        </li>
    );
};
