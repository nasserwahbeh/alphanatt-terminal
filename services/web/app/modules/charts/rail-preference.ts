const COOKIE_NAME = 'aln-chart-rail';
const COLLAPSED = 'collapsed';
const MAX_AGE_SECONDS = 60 * 60 * 24 * 365;

/** Whether a request's cookies ask for the collapsed rail. */
export const isRailCollapsed = (request: Request): boolean =>
    (request.headers.get('cookie') ?? '')
        .split(';')
        .some((pair) => pair.trim() === `${COOKIE_NAME}=${COLLAPSED}`);

/** Remembers the rail state so the next document renders it without a flash. */
export const rememberRail = (isCollapsed: boolean): void => {
    document.cookie = `${COOKIE_NAME}=${isCollapsed ? COLLAPSED : 'open'}; path=/; max-age=${MAX_AGE_SECONDS}; samesite=lax`;
};
