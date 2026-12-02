const BROWSERS = [
    { pattern: /Edg\//, name: 'Edge' },
    { pattern: /OPR\//, name: 'Opera' },
    { pattern: /Firefox\//, name: 'Firefox' },
    { pattern: /Chrome\//, name: 'Chrome' },
    { pattern: /Safari\//, name: 'Safari' },
];

const SYSTEMS = [
    { pattern: /iPhone|iPad/, name: 'iOS' },
    { pattern: /Android/, name: 'Android' },
    { pattern: /Windows/, name: 'Windows' },
    { pattern: /Mac OS X/, name: 'macOS' },
    { pattern: /Linux/, name: 'Linux' },
];

/** Readable browser and system for a session, for example "Chrome on Windows". */
export const describeDevice = (userAgent: string | null | undefined): string => {
    const browser = BROWSERS.find(({ pattern }) => pattern.test(userAgent ?? ''));
    const system = SYSTEMS.find(({ pattern }) => pattern.test(userAgent ?? ''));

    if (!browser || !system) {
        return 'Unrecognised browser';
    }

    return `${browser.name} on ${system.name}`;
};
