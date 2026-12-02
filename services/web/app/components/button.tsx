import { cva } from 'class-variance-authority';
import type { VariantProps } from 'class-variance-authority';
import { LoaderCircle } from 'lucide-react';
import type { ComponentProps } from 'react';
import { Slot } from 'radix-ui';
import { cn } from '~/cn';

export const buttonVariants = cva(
    'inline-flex items-center justify-center gap-2 rounded-aln-control font-medium whitespace-nowrap transition-[transform,background-color,border-color,color] duration-100 select-none active:scale-[0.98] disabled:pointer-events-none disabled:opacity-50 aria-busy:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0',
    {
        variants: {
            variant: {
                primary:
                    'bg-aln-action text-aln-text-inverse hover:bg-aln-action-hover active:bg-aln-action-hover',
                secondary:
                    'border border-aln-outline text-aln-text hover:bg-aln-hover active:bg-aln-pressed',
                ghost: 'text-aln-text-secondary hover:bg-aln-hover hover:text-aln-text active:bg-aln-pressed',
                destructive:
                    'border border-aln-down text-aln-down hover:bg-aln-down-soft active:bg-aln-down-soft',
            },
            size: {
                small: 'h-8 px-3 text-aln-body pointer-coarse:h-10',
                medium: 'h-10 px-4 text-aln-reading',
                icon: 'size-8 text-aln-body pointer-coarse:size-10',
            },
        },
        defaultVariants: { variant: 'secondary', size: 'small' },
    },
);

interface ButtonProps extends ComponentProps<'button'>, VariantProps<typeof buttonVariants> {
    /** Renders the single child element with button styling, for links. */
    asChild?: boolean;
    /** Shows progress inside the button and blocks repeat activation. */
    isPending?: boolean;
}

export const Button = ({
    asChild = false,
    isPending = false,
    variant,
    size,
    className,
    children,
    ...props
}: ButtonProps) => {
    const classes = cn(buttonVariants({ variant, size }), className);

    if (asChild) {
        return (
            <Slot.Root className={classes} {...props}>
                {children}
            </Slot.Root>
        );
    }

    return (
        <button type="button" className={classes} aria-busy={isPending || undefined} {...props}>
            {isPending && <LoaderCircle className="motion-safe:animate-spin" aria-hidden />}
            {children}
        </button>
    );
};
