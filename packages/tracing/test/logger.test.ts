import { Writable } from 'node:stream';
import { describe, expect, it } from 'vitest';
import { createLogger, withRequestContext } from '../src/index.ts';

const captureLines = () => {
    const lines: string[] = [];
    const destination = new Writable({
        write: (chunk: Buffer, _encoding, callback) => {
            lines.push(chunk.toString());
            callback();
        },
    });

    return { lines, destination };
};

describe('createLogger', () => {
    it('stamps service, event and the request id from context', () => {
        const { lines, destination } = captureLines();
        const logger = createLogger({
            service: 'market',
            level: 'info',
            redact: [],
            destination,
        });

        withRequestContext({ requestId: 'req-1' }, () => {
            logger.info({ symbol: 'BTC' }, 'candles.synced');
        });

        expect(JSON.parse(lines[0] ?? '')).toMatchObject({
            service: 'market',
            level: 'info',
            event: 'candles.synced',
            request_id: 'req-1',
            symbol: 'BTC',
        });
    });

    it('censors redacted paths', () => {
        const { lines, destination } = captureLines();
        const logger = createLogger({
            service: 'web',
            level: 'info',
            redact: ['password'],
            destination,
        });

        logger.info({ password: 'hunter2' }, 'auth.attempted');

        expect(lines[0]).not.toContain('hunter2');
    });
});
