interface RampKeyProps {
    gradient: string;
    lowLabel: string;
    highLabel: string;
}

/** Names the two ends of a colour ramp. */
export const RampKey = ({ gradient, lowLabel, highLabel }: RampKeyProps) => (
    <div data-numeric className="flex items-center gap-2 text-aln-footnote text-aln-text-muted">
        {lowLabel}
        <span
            aria-hidden
            className="h-2 w-16 rounded-aln-pill sm:w-24"
            style={{ backgroundImage: gradient }}
        />
        {highLabel}
    </div>
);
