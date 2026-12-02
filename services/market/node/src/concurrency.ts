/**
 * Maps `items` through `callback` with at most `limit` calls in flight, preserving order. A
 * failure starts no further calls and rejects once the ones in flight have settled.
 */
export const mapWithConcurrency = async <Item, Result>(
    items: readonly Item[],
    limit: number,
    callback: (item: Item) => Promise<Result>,
): Promise<Result[]> => {
    const results: Result[] = [];
    const pending = items.entries();
    const failures: unknown[] = [];

    const drain = async () => {
        for (const [index, item] of pending) {
            try {
                results[index] = await callback(item);
            } catch (error) {
                failures.push(error);
            }

            if (failures.length > 0) {
                return;
            }
        }
    };

    await Promise.all(Array.from({ length: Math.min(limit, items.length) }, drain));

    if (failures.length > 0) {
        throw failures[0];
    }

    return results;
};
