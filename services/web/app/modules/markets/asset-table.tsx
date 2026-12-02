import type { Asset } from '@alphanatt/market-sdk';
import { ArrowDown, ArrowUp, Search } from 'lucide-react';
import { useDeferredValue, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { cn } from '~/cn';
import { Button } from '~/components/button';
import { Panel } from '~/components/panel';
import { StatusMessage } from '~/components/status-message';
import { ASSET_COLUMNS, renderTrend } from './asset-columns';
import type { SortKey } from './asset-columns';

type SortOrder = 'asc' | 'desc';

interface SortState {
    key: SortKey;
    order: SortOrder;
}

const DEFAULT_SORT: SortState = { key: 'rank', order: 'asc' };
const ARIA_SORT: Record<SortOrder, 'ascending' | 'descending'> = {
    asc: 'ascending',
    desc: 'descending',
};

const parseSort = (searchParams: URLSearchParams): SortState => {
    const column = ASSET_COLUMNS.find((candidate) => candidate.key === searchParams.get('sort'));

    if (!column) {
        return DEFAULT_SORT;
    }

    return { key: column.key, order: searchParams.get('order') === 'asc' ? 'asc' : 'desc' };
};

/** Orders assets by a reading. Missing readings sink to the end in both directions. */
const sortAssets = (assets: readonly Asset[], { key, order }: SortState): Asset[] =>
    assets.toSorted((left, right) => {
        const leftValue = left[key];
        const rightValue = right[key];

        if (leftValue === null || rightValue === null) {
            return Number(leftValue === null) - Number(rightValue === null);
        }

        return order === 'asc' ? leftValue - rightValue : rightValue - leftValue;
    });

const matchesFilter = (asset: Asset, filter: string) => {
    const needle = filter.trim().toLowerCase();

    return asset.symbol.toLowerCase().includes(needle) || asset.name.toLowerCase().includes(needle);
};

interface AssetTableProps {
    assets: readonly Asset[];
    /** The last refresh failed, so prices are older than they look. */
    isStale: boolean;
}

/** Sortable list of every tracked asset. Sort order lives in the URL. */
export const AssetTable = ({ assets, isStale }: AssetTableProps) => {
    const [searchParams, setSearchParams] = useSearchParams();
    const [filter, setFilter] = useState('');
    const deferredFilter = useDeferredValue(filter);
    const sort = parseSort(searchParams);

    const visibleAssets = sortAssets(
        assets.filter((asset) => matchesFilter(asset, deferredFilter)),
        sort,
    );

    const toggleSort = (key: SortKey) => {
        const isFlip = sort.key === key && sort.order === 'desc';

        setSearchParams(
            { sort: key, order: isFlip ? 'asc' : 'desc' },
            { replace: true, preventScrollReset: true },
        );
    };

    return (
        <Panel aria-label="Assets" className="@container overflow-clip">
            <div className="flex items-center justify-between gap-4 border-b border-aln-line p-2 ps-4">
                <h2 className="font-medium">Assets</h2>
                <output className="me-auto text-aln-footnote text-aln-caution">
                    {isStale && 'Prices are not updating. Trying again.'}
                </output>
                <label className="relative">
                    <span className="sr-only">Filter assets</span>
                    <Search
                        className="pointer-events-none absolute inset-y-0 start-2 my-auto size-4 text-aln-text-muted"
                        aria-hidden
                    />
                    <input
                        type="search"
                        value={filter}
                        onChange={(event) => {
                            setFilter(event.target.value);
                        }}
                        placeholder="Filter"
                        className="h-8 w-32 rounded-aln-control border border-aln-outline bg-aln-canvas ps-8 pe-2 transition-colors duration-100 placeholder:text-aln-text-muted hover:border-aln-text-secondary @lg:w-56 pointer-coarse:h-10"
                    />
                </label>
            </div>

            <table className="w-full border-separate border-spacing-0 text-end">
                <thead className="text-aln-footnote text-aln-text-muted">
                    <tr className="[&>th]:sticky [&>th]:top-12 [&>th]:z-(--z-aln-base) [&>th]:border-b [&>th]:border-aln-line [&>th]:bg-aln-surface [&>th]:font-medium">
                        <th scope="col" className="hidden w-12 ps-4 text-start @lg:table-cell">
                            #
                        </th>
                        <th scope="col" className="px-3 text-start @sm:px-4 @lg:ps-0">
                            Name
                        </th>
                        {ASSET_COLUMNS.map((column) => {
                            const isSorted = sort.key === column.key;
                            const Arrow = sort.order === 'asc' ? ArrowUp : ArrowDown;

                            return (
                                <th
                                    key={column.key}
                                    scope="col"
                                    aria-sort={isSorted ? ARIA_SORT[sort.order] : undefined}
                                    className={column.className}
                                >
                                    <button
                                        type="button"
                                        onClick={() => {
                                            toggleSort(column.key);
                                        }}
                                        className={cn(
                                            'inline-flex h-9 items-center gap-1 rounded-aln-control px-3 -outline-offset-2 transition-colors duration-100 hover:text-aln-text active:text-aln-text @sm:px-4',
                                            isSorted && 'text-aln-text',
                                        )}
                                    >
                                        {isSorted && <Arrow className="size-3" aria-hidden />}
                                        {column.label}
                                    </button>
                                </th>
                            );
                        })}
                        <th scope="col" className="hidden px-4 @3xl:table-cell">
                            Last 7 days
                        </th>
                    </tr>
                </thead>
                <tbody>
                    {visibleAssets.map((asset) => (
                        <tr
                            key={asset.symbol}
                            className="relative h-12 transition-colors duration-75 hover:bg-aln-raised has-[a:active]:bg-aln-overlay [&:not(:last-child)>*]:border-b [&>*]:border-aln-line"
                        >
                            <td className="hidden ps-4 text-start text-aln-text-muted @lg:table-cell">
                                {asset.rank}
                            </td>
                            <th
                                scope="row"
                                className="px-3 text-start font-normal @sm:px-4 @lg:ps-0"
                            >
                                <Link
                                    to={`/charts/price/${asset.symbol}`}
                                    prefetch="intent"
                                    viewTransition
                                    className="grid -outline-offset-2 after:absolute after:inset-0 @lg:flex @lg:items-baseline @lg:gap-2"
                                >
                                    <span className="font-semibold">{asset.symbol}</span>
                                    <span className="max-w-32 truncate text-aln-footnote text-aln-text-muted @lg:max-w-40">
                                        {asset.name}
                                    </span>
                                </Link>
                            </th>
                            {ASSET_COLUMNS.map((column) => (
                                <td
                                    key={column.key}
                                    className={cn('px-3 @sm:px-4', column.className)}
                                >
                                    {column.renderCell(asset)}
                                </td>
                            ))}
                            <td className="hidden w-36 px-4 @3xl:table-cell">
                                {renderTrend(asset)}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>

            {visibleAssets.length === 0 && (
                <StatusMessage
                    title={`No asset matches “${deferredFilter}”`}
                    detail="Check the spelling, or clear the filter to see every tracked asset."
                >
                    <Button
                        onClick={() => {
                            setFilter('');
                        }}
                    >
                        Clear filter
                    </Button>
                </StatusMessage>
            )}
        </Panel>
    );
};
