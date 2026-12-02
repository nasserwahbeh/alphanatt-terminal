import { RadioGroup } from 'radix-ui';
import { cn } from '~/cn';

interface SegmentedControlProps<Value extends string> {
    /** Accessible name of the choice, for example "Time range". */
    label: string;
    value: Value;
    options: readonly { value: Value; label: string }[];
    onValueChange: (value: Value) => void;
    className?: string;
}

/** Mutually exclusive choice between a few short options. */
export const SegmentedControl = <Value extends string>({
    label,
    value,
    options,
    onValueChange,
    className,
}: SegmentedControlProps<Value>) => {
    const selectedIndex = options.findIndex((option) => option.value === value);

    return (
        <RadioGroup.Root
            aria-label={label}
            value={value}
            orientation="horizontal"
            onValueChange={(next) => {
                const option = options.find((candidate) => candidate.value === next);

                if (option) {
                    onValueChange(option.value);
                }
            }}
            className={cn(
                'relative inline-grid h-8 auto-cols-fr grid-flow-col rounded-aln-control bg-aln-raised p-1 pointer-coarse:h-10',
                className,
            )}
        >
            {selectedIndex >= 0 && (
                <span
                    aria-hidden
                    className="absolute inset-y-1 start-1 rounded-aln-inset bg-aln-overlay ring-1 ring-aln-line transition-transform duration-300 ease-aln-spring"
                    style={{
                        width: `calc((100% - 8px) / ${options.length})`,
                        transform: `translateX(${selectedIndex * 100}%)`,
                    }}
                />
            )}
            {options.map((option) => (
                <RadioGroup.Item
                    key={option.value}
                    value={option.value}
                    className="relative min-w-9 rounded-aln-inset px-2 text-aln-footnote font-medium text-aln-text-muted transition-colors duration-100 hover:text-aln-text active:text-aln-text data-[state=checked]:text-aln-text"
                >
                    {option.label}
                </RadioGroup.Item>
            ))}
        </RadioGroup.Root>
    );
};
