/** Ranks whole-prefix matches over word starts over anything else. Never fuzzy. */
export const scoreMatch = (value: string, search: string): number => {
    const candidate = value.toLowerCase();
    const needle = search.trim().toLowerCase();

    if (candidate.startsWith(needle)) {
        return 1;
    }

    if (candidate.includes(` ${needle}`)) {
        return 0.6;
    }

    return candidate.includes(needle) ? 0.2 : 0;
};
