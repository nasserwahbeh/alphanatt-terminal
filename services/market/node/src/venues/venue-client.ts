import { setTimeout as delay } from 'node:timers/promises';
import { z } from 'zod';

const REQUEST_TIMEOUT_MS = 10_000;
const MAX_ATTEMPTS = 3;
const BACKOFF_BASE_MS = 500;
const LONGEST_RETRY_AFTER_MS = 10_000;
const RETRYABLE_STATUSES = new Set([408, 425, 429, 500, 502, 503, 504]);
const REPORTED_ISSUES = 3;

export interface VenueClientOptions {
    venue: string;
    baseUrl: string;
    /** Cuts requests and retries short when the worker is shutting down. */
    signal: AbortSignal;
}

export interface VenueRequest<Schema extends z.ZodType> {
    path: string;
    query?: Record<string, string | number>;
    /** JSON body. Its presence makes the request a POST. */
    body?: unknown;
    schema: Schema;
}

/** A venue answered with something other than a usable payload. */
export class VenueError extends Error {
    readonly venue: string;
    readonly status: number | undefined;

    constructor(venue: string, message: string, options?: { status?: number; cause?: unknown }) {
        super(`${venue}: ${message}`, { cause: options?.cause });
        this.name = 'VenueError';
        this.venue = venue;
        this.status = options?.status;
    }
}

const getBackoffMs = (attempt: number): number =>
    BACKOFF_BASE_MS * 2 ** attempt * (0.5 + Math.random() / 2);

/** How long the venue asked to be left alone, when it said so in seconds. */
const getRetryAfterMs = ({ headers }: Response): number | undefined => {
    const seconds = Number(headers.get('retry-after') ?? Number.NaN);

    return Number.isFinite(seconds) ? seconds * 1000 : undefined;
};

/** Keyless JSON HTTP client with a deadline, bounded retries and schema-checked responses. */
export class VenueClient {
    readonly #venue: string;
    readonly #baseUrl: string;
    readonly #signal: AbortSignal;

    constructor({ venue, baseUrl, signal }: VenueClientOptions) {
        this.#venue = venue;
        this.#baseUrl = baseUrl;
        this.#signal = signal;
    }

    async request<Schema extends z.ZodType>({
        path,
        query = {},
        body,
        schema,
    }: VenueRequest<Schema>): Promise<z.output<Schema>> {
        const url = new URL(`${this.#baseUrl}${path}`);

        for (const [name, value] of Object.entries(query)) {
            url.searchParams.set(name, String(value));
        }

        const parsed = schema.safeParse(await this.#readJson(url, body));

        if (!parsed.success) {
            throw new VenueError(this.#venue, `unexpected payload from ${path}`, {
                cause: new z.ZodError(parsed.error.issues.slice(0, REPORTED_ISSUES)),
            });
        }

        return parsed.data;
    }

    async #readJson(url: URL, body: unknown): Promise<unknown> {
        for (let attempt = 0; ; attempt += 1) {
            const isLastAttempt = attempt === MAX_ATTEMPTS - 1;

            try {
                const response = await this.#send(url, body);

                if (response.ok) {
                    return await response.json();
                }

                await response.body?.cancel();

                const retryAfterMs = getRetryAfterMs(response) ?? getBackoffMs(attempt);

                if (
                    isLastAttempt ||
                    retryAfterMs > LONGEST_RETRY_AFTER_MS ||
                    !RETRYABLE_STATUSES.has(response.status)
                ) {
                    throw new VenueError(
                        this.#venue,
                        `HTTP ${response.status} from ${url.pathname}`,
                        { status: response.status },
                    );
                }

                await delay(retryAfterMs, undefined, { signal: this.#signal });
            } catch (error) {
                if (error instanceof VenueError) {
                    throw error;
                }

                if (isLastAttempt || this.#signal.aborted) {
                    throw new VenueError(this.#venue, `no answer from ${url.pathname}`, {
                        cause: error,
                    });
                }

                await delay(getBackoffMs(attempt), undefined, { signal: this.#signal });
            }
        }
    }

    #send(url: URL, body: unknown): Promise<Response> {
        const signal = AbortSignal.any([this.#signal, AbortSignal.timeout(REQUEST_TIMEOUT_MS)]);

        return body === undefined
            ? fetch(url, { signal })
            : fetch(url, {
                  signal,
                  method: 'POST',
                  headers: { 'content-type': 'application/json' },
                  body: JSON.stringify(body),
              });
    }
}
