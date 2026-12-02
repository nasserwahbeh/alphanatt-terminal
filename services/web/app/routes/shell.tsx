import { data as respond, Link, Outlet } from 'react-router';
import { ShellHeader } from '~/components/shell-header';
import { REPOSITORY_URL } from '~/repository';
import { readSession } from '~/server/auth';
import type { Route } from './+types/shell';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const loader = async ({ request }: Route.LoaderArgs) => {
    const { session, headers } = await readSession(request);

    return respond({ userName: session?.user.name ?? null }, { headers });
};

/** The signed-in user changes only through a form submission. */
export const shouldRevalidate = ({ formMethod }: { formMethod?: string }) =>
    formMethod !== undefined && formMethod !== 'GET';

export default function ShellRoute({ loaderData }: Route.ComponentProps) {
    return (
        <div className="grid min-h-dvh grid-rows-[auto_1fr_auto]">
            <a
                href="#content"
                className="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-2 focus:z-(--z-aln-tooltip) focus:rounded-aln-control focus:bg-aln-action focus:px-3 focus:py-2 focus:text-aln-text-inverse"
            >
                Skip to content
            </a>
            <ShellHeader userName={loaderData.userName} />
            <div id="content" className="min-w-0">
                <Outlet />
            </div>
            <footer className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 border-t border-aln-line px-4 py-4 text-aln-footnote text-aln-text-muted">
                <p>Research tool, not investment advice. Readings can be delayed or wrong.</p>
                <nav aria-label="Footer" className="flex gap-4 [&>a]:py-1">
                    <a
                        href={REPOSITORY_URL}
                        target="_blank"
                        rel="noreferrer"
                        className="hover:text-aln-text"
                    >
                        Source on GitHub
                    </a>
                    <Link to="/privacy-policy" className="hover:text-aln-text">
                        Privacy
                    </Link>
                    <Link to="/terms-of-service" className="hover:text-aln-text">
                        Terms
                    </Link>
                </nav>
            </footer>
        </div>
    );
}
