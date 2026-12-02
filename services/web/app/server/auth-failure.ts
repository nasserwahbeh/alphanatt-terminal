import { z } from 'zod';

const RATE_LIMITED_STATUS = 429;

const AuthFailure = z.object({ code: z.string() });

/** Machine-readable reason an auth response failed. */
export const readAuthFailure = async (response: Response): Promise<string> => {
    if (response.status === RATE_LIMITED_STATUS) {
        return 'RATE_LIMITED';
    }

    const failure = AuthFailure.safeParse(await response.json().catch(() => null));

    return failure.success ? failure.data.code : 'UNKNOWN';
};
