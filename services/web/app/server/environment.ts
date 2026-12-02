import { z } from 'zod';

const Environment = z
    .object({
        NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
        ALN_DATABASE_URL: z.url(),
        ALN_MARKET_API_URL: z.url(),
        ALN_PUBLIC_URL: z.url(),
        ALN_AUTH_SECRET: z.string().min(32),
        ALN_LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
        AUTH_GOOGLE_ID: z.string().optional(),
        AUTH_GOOGLE_SECRET: z.string().optional(),
        AUTH_GITHUB_ID: z.string().optional(),
        AUTH_GITHUB_SECRET: z.string().optional(),
    })
    .transform((values) => ({
        isProduction: values.NODE_ENV === 'production',
        databaseUrl: values.ALN_DATABASE_URL,
        marketApiUrl: values.ALN_MARKET_API_URL,
        publicUrl: values.ALN_PUBLIC_URL,
        authSecret: values.ALN_AUTH_SECRET,
        logLevel: values.ALN_LOG_LEVEL,
        google:
            values.AUTH_GOOGLE_ID && values.AUTH_GOOGLE_SECRET
                ? { clientId: values.AUTH_GOOGLE_ID, clientSecret: values.AUTH_GOOGLE_SECRET }
                : undefined,
        github:
            values.AUTH_GITHUB_ID && values.AUTH_GITHUB_SECRET
                ? { clientId: values.AUTH_GITHUB_ID, clientSecret: values.AUTH_GITHUB_SECRET }
                : undefined,
    }));

/** Validated process configuration. Reading it fails fast when a variable is missing. */
export const environment = Environment.parse(process.env);
