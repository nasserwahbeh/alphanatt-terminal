const EXPIRY_FORMAT = new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
});

/** Short option expiry with its year, such as `Dec 25 ’26`. */
export const formatExpiry = (expiry: string): string => {
    const date = new Date(expiry);

    return `${EXPIRY_FORMAT.format(date)} ’${String(date.getUTCFullYear()).slice(2)}`;
};
