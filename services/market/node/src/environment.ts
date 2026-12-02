import { z } from 'zod';

const Environment = z
    .object({
        ALN_DATABASE_URL: z.url(),
        ALN_PORT: z.coerce.number().int().optional(),
        PORT: z.coerce.number().int().optional(),
        ALN_LOG_LEVEL: z.enum(['trace', 'debug', 'info', 'warn', 'error', 'fatal']).default('info'),
        GIT_SHA: z.string().optional(),
        RAILWAY_GIT_COMMIT_SHA: z.string().optional(),
    })
    .transform((variables) => ({
        databaseUrl: variables.ALN_DATABASE_URL,
        port: variables.ALN_PORT ?? variables.PORT,
        logLevel: variables.ALN_LOG_LEVEL,
        gitSha: variables.GIT_SHA ?? variables.RAILWAY_GIT_COMMIT_SHA ?? 'unknown',
        buildTime: process.env['BUILD_TIME'] ?? 'unknown',
        startedAt: new Date().toISOString(),
    }));

export type Environment = z.output<typeof Environment>;

/** Reads and validates the process environment, throwing a readable error when it is incomplete. */
export const loadEnvironment = (): Environment => {
    const parsed = Environment.safeParse(process.env);

    if (!parsed.success) {
        throw new Error(`Invalid environment: ${z.prettifyError(parsed.error)}`);
    }

    return parsed.data;
};
