import { Suspense } from 'react';
import { Await } from 'react-router';
import type { ShouldRevalidateFunctionArgs } from 'react-router';
import { DcaHighlight, DcaHighlightSkeleton } from '~/modules/indicators/dca-highlight';
import { ScriptLibrary } from '~/modules/indicators/script-library';
import { describePage } from '~/page-meta';
import { market } from '~/server/market';
import type { Route } from './+types/index';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const meta: Route.MetaFunction = () =>
    describePage({
        title: 'Indicators',
        description:
            'A live Bitcoin accumulation model and a library of free TradingView scripts for trend, momentum, volatility and volume.',
    });

export const loader = () => ({
    valuation: market.GET('/v1/dca-valuation').then((result) => result.data ?? null),
});

/** Filtering only changes search params, which the loader does not read. */
export const shouldRevalidate = ({
    currentUrl,
    nextUrl,
    defaultShouldRevalidate,
}: ShouldRevalidateFunctionArgs) => currentUrl.search === nextUrl.search && defaultShouldRevalidate;

export default function IndicatorsRoute({ loaderData }: Route.ComponentProps) {
    return (
        <main className="mx-auto grid w-full max-w-aln-library gap-8 px-4 pt-6 pb-16">
            <h1 className="text-aln-headline font-semibold">Indicators</h1>

            <Suspense fallback={<DcaHighlightSkeleton />}>
                <Await
                    resolve={loaderData.valuation}
                    errorElement={<DcaHighlight valuation={null} />}
                >
                    {(valuation) => <DcaHighlight valuation={valuation} />}
                </Await>
            </Suspense>

            <ScriptLibrary />
        </main>
    );
}
