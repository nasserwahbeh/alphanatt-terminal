import { DrizzleQueryError } from 'drizzle-orm';

/** The requested asset is not part of the tracked universe. */
export class AssetNotFoundError extends Error {
    constructor(symbol: string) {
        super(`${symbol} is not a tracked asset.`);
        this.name = 'AssetNotFoundError';
    }
}

/** The series exists but the worker has not stored enough of it yet. */
export class SeriesNotReadyError extends Error {
    constructor(series: string) {
        super(`${series} has not finished its first sync.`);
        this.name = 'SeriesNotReadyError';
    }
}

/** A pagination cursor that this API did not issue. */
export class InvalidCursorError extends Error {
    constructor() {
        super('The cursor is malformed.');
        this.name = 'InvalidCursorError';
    }
}

/**
 * The driver's error behind a failed query. Drizzle's own repeats the statement and every bound
 * value, which for a batch insert is hundreds of kilobytes.
 */
export const unwrapQueryError = (error: unknown): unknown =>
    error instanceof DrizzleQueryError ? (error.cause ?? error.name) : error;
