import { formatDate } from '~/format';

const SECONDS_PER_DAY = 86_400;

const instantFormat = new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: 'UTC',
});

/** Unix seconds at the start of a `YYYY-MM-DD` day in UTC. */
export const toUnixSeconds = (date: string): number => Date.parse(date) / 1000;

/** Formats unix seconds, adding the UTC time of day when the series is intraday. */
export const formatChartTime = (seconds: number, isIntraday: boolean): string => {
    const instant = new Date(seconds * 1000);

    return isIntraday ? `${instantFormat.format(instant)} UTC` : formatDate(instant.toISOString());
};

/** First time inside a trailing window of `days` ending at `lastSeconds`. */
export const getWindowStart = (lastSeconds: number, days: number): number =>
    lastSeconds - days * SECONDS_PER_DAY;
