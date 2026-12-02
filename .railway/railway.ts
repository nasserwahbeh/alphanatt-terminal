import { defineRailway, github, postgres, preserve, project, service, volume } from 'railway/iac';

const REGION = 'us-west2';
const PORT = '8080';
const PUBLIC_URL = 'https://www.alphanatt.com';
const SHARED_WATCH_PATTERNS = [
    'packages/**',
    'infra/docker/**',
    '.npmrc',
    'package.json',
    'pnpm-lock.yaml',
    'pnpm-workspace.yaml',
    'tsconfig.base.json',
    'turbo.json',
];

const source = github('nasserwahbeh/alphanatt-terminal', { branch: 'main', checkSuites: true });

const describeBuild = (watchPatterns: string[]) => ({
    builder: 'DOCKERFILE' as const,
    dockerfilePath: 'infra/docker/service.Dockerfile',
    watchPatterns: [...SHARED_WATCH_PATTERNS, ...watchPatterns],
});

const RELEASE_POLICY = {
    drainingSeconds: 25,
    restartPolicyType: 'ON_FAILURE' as const,
    restartPolicyMaxRetries: 10,
};

export default defineRailway(() => {
    const database = postgres('Postgres', { region: REGION });
    const databaseVolume = volume('postgres-volume', {
        region: REGION,
        sizeMB: 5000,
        allowOnlineResize: true,
        alerts: { usage: { '80': {}, '95': {}, '100': {} } },
    });

    database.deploy = { multiRegionConfig: { [REGION]: { numReplicas: 1 } } };
    database.networking = { privateNetworkEndpoint: 'postgres' };

    const marketApi = service('market-api', {
        source,
        replicas: { [REGION]: 1 },
        build: describeBuild(['services/market/node/**']),
        preDeploy: 'node dist/migrate.js',
        start: 'node --import @alphanatt/tracing/register dist/api.js',
        healthcheck: '/readyz',
        healthcheckTimeout: 120,
        deploy: { ...RELEASE_POLICY, overlapSeconds: 10 },
        env: {
            PACKAGE: '@alphanatt/market',
            PORT,
            ALN_DATABASE_URL: database.env.DATABASE_URL,
        },
    });

    const marketWorker = service('market-worker', {
        source,
        replicas: { [REGION]: 1 },
        build: describeBuild(['services/market/node/**']),
        preDeploy: 'node dist/migrate.js',
        start: 'node --import @alphanatt/tracing/register dist/worker.js',
        healthcheck: '/livez',
        healthcheckTimeout: 120,
        deploy: RELEASE_POLICY,
        env: {
            PACKAGE: '@alphanatt/market',
            PORT,
            ALN_DATABASE_URL: database.env.DATABASE_URL,
        },
    });

    const web = service('web', {
        source,
        replicas: { [REGION]: 1 },
        build: describeBuild(['services/web/**', 'services/market/sdk/**']),
        preDeploy:
            '/bin/sh -c "node dist/node/migrate.js && node dist/node/import-legacy-accounts.js"',
        start: 'node --import @alphanatt/tracing/register dist/node/index.js',
        healthcheck: '/readyz',
        healthcheckTimeout: 120,
        deploy: { ...RELEASE_POLICY, overlapSeconds: 10 },
        domains: ['alphanatt.com', 'www.alphanatt.com'],
        env: {
            PACKAGE: '@alphanatt/web',
            PORT,
            ALN_DATABASE_URL: database.env.DATABASE_URL,
            ALN_MARKET_API_URL: `http://\${{market-api.RAILWAY_PRIVATE_DOMAIN}}:${PORT}`,
            ALN_PUBLIC_URL: PUBLIC_URL,
            ALN_AUTH_SECRET: '${{AUTH_SECRET}}',
            ALN_LEGACY_DATABASE_URL: '${{DATABASE_URL}}',
            AUTH_SECRET: preserve(),
            AUTH_GOOGLE_ID: preserve(),
            AUTH_GOOGLE_SECRET: preserve(),
            AUTH_GITHUB_ID: preserve(),
            AUTH_GITHUB_SECRET: preserve(),
            // The database accounts are imported from. Remove once it is retired.
            DATABASE_URL: preserve(),
        },
    });

    return project('selfless-nature', {
        resources: [web, marketApi, marketWorker, database, databaseVolume],
    });
});
