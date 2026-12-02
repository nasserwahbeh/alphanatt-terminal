export const MS_PER_DAY = 86_400_000;

/** Calendar day in UTC, `YYYY-MM-DD`, that contains `time`. */
export const formatDate = (time: Date | number): string =>
    new Date(time).toISOString().slice(0, 10);

/** Calendar day in UTC `days` before now. */
export const getDateDaysAgo = (days: number): string => formatDate(Date.now() - days * MS_PER_DAY);
