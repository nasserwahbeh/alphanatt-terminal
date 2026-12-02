const PLACEHOLDER_ORIGIN = 'https://terminal.invalid';

/** Where to go after signing in: a path on this site, or the fallback for anything else. */
export const getNextPath = (url: string, fallback: string): string => {
    const requestedPath = new URL(url).searchParams.get('next');

    if (!requestedPath?.startsWith('/') || !URL.canParse(requestedPath, PLACEHOLDER_ORIGIN)) {
        return fallback;
    }

    const target = new URL(requestedPath, PLACEHOLDER_ORIGIN);

    if (target.origin !== PLACEHOLDER_ORIGIN) {
        return fallback;
    }

    const path = `${target.pathname}${target.search}${target.hash}`;

    // `/.//host` normalises to a protocol-relative `//host`.
    return path.startsWith('//') ? fallback : path;
};
