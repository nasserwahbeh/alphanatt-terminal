interface ThresholdSliderProps {
    /** Weakest intensity shown, from 0 to 100. */
    value: number;
    onValueChange: (value: number) => void;
}

const MAX_THRESHOLD = 90;

/** Hides weak liquidation levels so the heavy ones stand out. */
export const ThresholdSlider = ({ value, onValueChange }: ThresholdSliderProps) => (
    <label className="flex items-center gap-3 text-aln-footnote whitespace-nowrap text-aln-text-muted">
        Hide below
        <input
            type="range"
            min={0}
            max={MAX_THRESHOLD}
            value={value}
            onChange={(event) => {
                onValueChange(event.target.valueAsNumber);
            }}
            className="h-8 w-16 cursor-pointer accent-aln-action sm:w-28 pointer-coarse:h-10"
        />
        <output className="w-6 text-end text-aln-text">{value}</output>
    </label>
);
