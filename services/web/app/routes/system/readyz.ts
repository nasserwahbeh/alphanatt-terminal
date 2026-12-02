import { database } from '~/server/database';
import { logger } from '~/server/logger';

const PROBE_TIMEOUT_MS = 800;

export const loader = async () => {
    try {
        await database.ping(PROBE_TIMEOUT_MS);

        return Response.json({ status: 'ready' });
    } catch (error) {
        logger.warn({ err: error }, 'readiness.failed');

        return Response.json({ status: 'unavailable' }, { status: 503 });
    }
};
