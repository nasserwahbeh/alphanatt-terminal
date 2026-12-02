import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
import { z } from 'zod';

const BUDGET_BYTES = 200_000;
const CLIENT_DIRECTORY = resolve('dist/client');
const SERVER_BUILD_URL = pathToFileURL(resolve('dist/server/index.js')).href;

const ManifestModule = z.object({ module: z.string(), imports: z.array(z.string()).default([]) });

const ServerBuild = z.object({
    assets: z.object({
        entry: ManifestModule,
        routes: z.record(
            z.string(),
            ManifestModule.extend({
                parentId: z.string().optional(),
                hasErrorBoundary: z.boolean(),
            }),
        ),
    }),
});

process.env['ALN_DATABASE_URL'] ??= 'postgres://unused:unused@localhost:1/unused';
process.env['ALN_MARKET_API_URL'] ??= 'http://localhost:1';
process.env['ALN_PUBLIC_URL'] ??= 'http://localhost:1';
process.env['ALN_AUTH_SECRET'] ??= 'bundle-size-check-never-signs-anything';

const { assets } = ServerBuild.parse(await import(SERVER_BUILD_URL));

const collectModules = (routeId: string): string[] => {
    const route = assets.routes[routeId];

    if (!route) {
        return [];
    }

    return [
        route.module,
        ...route.imports,
        ...(route.parentId ? collectModules(route.parentId) : []),
    ];
};

const measureFile = async (path: string) => {
    const contents = await readFile(resolve(CLIENT_DIRECTORY, `.${path}`));

    return gzipSync(contents).byteLength;
};

const measurements = await Promise.all(
    Object.keys(assets.routes).map(async (routeId) => {
        const modules = new Set([
            assets.entry.module,
            ...assets.entry.imports,
            ...collectModules(routeId),
        ]);
        const sizes = await Promise.all([...modules].map(measureFile));

        return { routeId, bytes: sizes.reduce((total, size) => total + size, 0) };
    }),
);

const oversized = measurements.filter((measurement) => measurement.bytes > BUDGET_BYTES);

for (const { routeId, bytes } of measurements.toSorted((left, right) => right.bytes - left.bytes)) {
    console.log(`${(bytes / 1000).toFixed(1).padStart(7)} kB  ${routeId}`);
}

if (oversized.length > 0) {
    console.error(`${oversized.length} route(s) exceed the ${BUDGET_BYTES / 1000} kB budget.`);
    process.exit(1);
}

process.exit(0);
