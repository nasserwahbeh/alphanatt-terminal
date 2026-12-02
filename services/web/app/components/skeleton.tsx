import type { ComponentProps } from 'react';
import { cn } from '~/cn';

/** Placeholder block. Compose several to match the layout that is loading. */
export const Skeleton = ({ className, ...props }: ComponentProps<'div'>) => (
    <div
        aria-hidden
        className={cn(
            'rounded-aln-control bg-aln-raised motion-safe:animate-aln-skeleton',
            className,
        )}
        {...props}
    />
);
