import { index, layout, prefix, route } from '@react-router/dev/routes';
import type { RouteConfig } from '@react-router/dev/routes';

export default [
    layout('routes/shell.tsx', [
        index('routes/markets.tsx'),

        route('charts', 'routes/charts/layout.tsx', [
            index('routes/charts/index.tsx'),
            route('price/:symbol?', 'routes/charts/price.tsx'),
            route('liquidation', 'routes/charts/liquidation.tsx'),
            route('iv-heatmap', 'routes/charts/iv-heatmap.tsx'),
            route('gex-heatmap', 'routes/charts/gex-heatmap.tsx'),
            route('seasonality', 'routes/charts/seasonality.tsx'),
            route('market-regime', 'routes/charts/market-regime.tsx'),
            route('crypto-breadth', 'routes/charts/crypto-breadth.tsx'),
            route('vwap-momentum', 'routes/charts/vwap-momentum.tsx'),
            route('vams', 'routes/charts/vams.tsx'),
            route('power-law', 'routes/charts/power-law.tsx'),
        ]),

        ...prefix('indicators', [
            index('routes/indicators/index.tsx'),
            route('dca', 'routes/indicators/dca.tsx'),
        ]),

        route('account', 'routes/account.tsx'),
        route('privacy-policy', 'routes/privacy-policy.tsx'),
        route('terms-of-service', 'routes/terms-of-service.tsx'),

        route('*', 'routes/not-found.tsx'),
    ]),

    layout('routes/auth/layout.tsx', [
        route('sign-in', 'routes/auth/sign-in.tsx'),
        route('sign-up', 'routes/auth/sign-up.tsx'),
    ]),
    route('sign-out', 'routes/auth/sign-out.ts'),

    ...prefix('api', [
        route('auth/*', 'routes/api/auth.ts'),
        route('assets', 'routes/api/assets.ts'),
        route('assets/:symbol/candles', 'routes/api/candles.ts'),
    ]),

    route('livez', 'routes/system/livez.ts'),
    route('readyz', 'routes/system/readyz.ts'),
    route('version', 'routes/system/version.ts'),
    route('robots.txt', 'routes/system/robots.ts'),
    route('sitemap.xml', 'routes/system/sitemap.ts'),

    route('dca', 'routes/legacy/dca.ts'),
    route('auth/signin', 'routes/legacy/sign-in.ts'),
    route('auth/signup', 'routes/legacy/sign-up.ts'),
] satisfies RouteConfig;
