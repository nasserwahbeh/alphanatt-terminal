import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState } from 'react';
import { Links, Meta, Outlet, Scripts, ScrollRestoration, useNavigation } from 'react-router';
import type { Route } from './+types/root';
import { useNonce } from './nonce';
import './root.css';

export { RouteError as ErrorBoundary } from './components/route-error';

const DEFAULT_TITLE = 'AlphaNatt Terminal';
const DEFAULT_DESCRIPTION =
    'Free, open-source crypto market terminal: prices, derivatives, options and quantitative models.';

export const meta: Route.MetaFunction = () => [
    { title: DEFAULT_TITLE },
    { name: 'description', content: DEFAULT_DESCRIPTION },
    { property: 'og:title', content: DEFAULT_TITLE },
    { property: 'og:description', content: DEFAULT_DESCRIPTION },
    { property: 'og:type', content: 'website' },
];

export const links: Route.LinksFunction = () => [
    { rel: 'icon', href: '/favicon.svg', type: 'image/svg+xml' },
];

const NavigationProgress = () => {
    const navigation = useNavigation();

    if (navigation.state === 'idle') {
        return null;
    }

    return (
        <div
            role="progressbar"
            aria-label="Loading page"
            className="fixed inset-x-0 top-0 z-(--z-aln-tooltip) h-0.5 origin-left bg-aln-text motion-safe:animate-aln-progress"
        />
    );
};

export function Layout({ children }: { children: React.ReactNode }) {
    const nonce = useNonce();

    return (
        <html lang="en">
            <head>
                <meta charSet="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <meta name="theme-color" content="#0b0c0e" />
                <Meta />
                <Links />
            </head>
            <body>
                {children}
                <ScrollRestoration nonce={nonce} />
                <Scripts nonce={nonce} />
            </body>
        </html>
    );
}

export default function Root() {
    const [queryClient] = useState(
        () => new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } }),
    );

    return (
        <QueryClientProvider client={queryClient}>
            <NavigationProgress />
            <Outlet />
        </QueryClientProvider>
    );
}
