import { cssColor } from './palette';
import type { ChartColor } from './palette';

interface SwatchProps {
    color: ChartColor;
    isDashed?: boolean;
}

/** Sample of a line, for legends. */
export const Swatch = ({ color, isDashed = false }: SwatchProps) => (
    <span
        aria-hidden
        className="h-0.5 w-4"
        style={{
            backgroundImage: `repeating-linear-gradient(to right, ${cssColor(color)} 0 4px, ${isDashed ? 'transparent' : cssColor(color)} 4px 6px)`,
        }}
    />
);
