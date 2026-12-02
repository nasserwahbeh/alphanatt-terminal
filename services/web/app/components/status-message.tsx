import type { ReactNode } from 'react';

interface StatusMessageProps {
    title: string;
    detail: string;
    /** Makes the title the page heading, when nothing else is on the page. */
    isPage?: boolean;
    /** Actions that recover from the condition. */
    children?: ReactNode;
}

/** Explains an empty or failed region and offers the way out. */
export const StatusMessage = ({ title, detail, isPage = false, children }: StatusMessageProps) => {
    const Title = isPage ? 'h1' : 'p';

    return (
        <div className="grid min-h-64 place-content-center justify-items-center gap-4 p-8 text-center">
            <div className="grid max-w-md gap-1">
                <Title className="text-aln-title font-medium text-balance">{title}</Title>
                <p className="text-aln-body text-pretty text-aln-text-secondary">{detail}</p>
            </div>
            {children}
        </div>
    );
};
