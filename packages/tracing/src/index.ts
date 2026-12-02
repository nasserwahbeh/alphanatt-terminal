import { trace } from '@opentelemetry/api';
import { pino } from 'pino';
import type { DestinationStream, Logger } from 'pino';
import { getRequestContext } from './context.ts';

export interface LoggerOptions {
    /** Service name stamped on every line. */
    service: string;
    /** Minimum level that is written. */
    level: string;
    /** Property paths whose values are censored, in pino's `redact` syntax. */
    redact: string[];
    /** Where lines are written. Defaults to stdout. */
    destination?: DestinationStream;
}

/**
 * Structured JSON logger that carries `request_id` and the active trace on every line.
 * The message is the stable event name: `logger.info({ symbol }, 'candles.synced')`.
 */
export const createLogger = ({ service, level, redact, destination }: LoggerOptions): Logger =>
    pino(
        {
            level,
            redact,
            base: { service },
            messageKey: 'event',
            timestamp: () => `,"timestamp":"${new Date().toISOString()}"`,
            formatters: { level: (label) => ({ level: label }) },
            mixin: () => {
                const span = trace.getActiveSpan()?.spanContext();

                return {
                    request_id: getRequestContext()?.requestId,
                    trace_id: span?.traceId,
                    span_id: span?.spanId,
                };
            },
        },
        destination ?? pino.destination(1),
    );

export { getRequestContext, withRequestContext } from './context.ts';
export { flushTraces } from './flush.ts';
export type { RequestContext } from './context.ts';
export type { Logger } from 'pino';
