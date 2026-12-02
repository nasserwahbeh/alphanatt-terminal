import { clsx } from 'clsx';
import type { ClassValue } from 'clsx';
import { extendTailwindMerge } from 'tailwind-merge';

const TEXT_SIZES = [
    'aln-caption',
    'aln-footnote',
    'aln-body',
    'aln-reading',
    'aln-title',
    'aln-headline',
    'aln-display',
];

const mergeClasses = extendTailwindMerge({
    extend: { classGroups: { 'font-size': [{ text: TEXT_SIZES }] } },
});

/** Joins class names, letting later Tailwind utilities win over earlier ones. */
export const cn = (...values: ClassValue[]): string => mergeClasses(clsx(values));
