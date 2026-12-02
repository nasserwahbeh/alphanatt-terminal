import { ArrowDown, ArrowUp } from 'lucide-react';
import { cn } from '~/cn';
import { formatSignedPct } from '~/format';

interface ChangeProps {
    percentage: number | null;
    /** Adds an arrow, for readings that stand alone outside a table. */
    hasArrow?: boolean;
    className?: string;
}

/** Signed percentage move. The sign carries the direction, colour reinforces it. */
export const Change = ({ percentage, hasArrow = false, className }: ChangeProps) => {
    const isUp = percentage !== null && percentage > 0;
    const isDown = percentage !== null && percentage < 0;
    const Arrow = isDown ? ArrowDown : ArrowUp;

    return (
        <span
            data-numeric
            className={cn(
                'inline-flex items-center gap-1 text-aln-text-secondary',
                isUp && 'text-aln-up',
                isDown && 'text-aln-down',
                className,
            )}
        >
            {hasArrow && (isUp || isDown) && <Arrow className="size-3" aria-hidden />}
            {formatSignedPct(percentage)}
        </span>
    );
};
