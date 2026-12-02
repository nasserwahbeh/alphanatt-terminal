/** Length of the run of matching items that ends a series. */
export const countTrailingDays = <Item>(
    items: readonly Item[],
    isMatch: (item: Item) => boolean,
): number => {
    const lastMiss = items.findLastIndex((item) => !isMatch(item));

    return items.length - 1 - lastMiss;
};
