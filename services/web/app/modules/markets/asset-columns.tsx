import type { Asset } from '@alphanatt/market-sdk';
import type { ReactNode } from 'react';
import { Change } from '~/components/change';
import { Sparkline } from '~/components/sparkline';
import { formatCompactUsd, formatPrice, formatSigned } from '~/format';

export type SortKey =
    | 'rank'
    | 'priceUsd'
    | 'change1hPct'
    | 'change24hPct'
    | 'change7dPct'
    | 'volume24hUsd'
    | 'marketCapUsd'
    | 'openInterestUsd'
    | 'openInterestChange24hPct'
    | 'fundingRate8hPct';

export interface AssetColumn {
    key: SortKey;
    label: string;
    /** Visibility by container width. Columns drop from the least to the most essential. */
    className: string;
    renderCell: (asset: Asset) => ReactNode;
}

const FUNDING_DECIMALS = 4;

export const ASSET_COLUMNS: readonly AssetColumn[] = [
    {
        key: 'priceUsd',
        label: 'Price',
        className: '',
        renderCell: (asset) => formatPrice(asset.priceUsd),
    },
    {
        key: 'change1hPct',
        label: '1h',
        className: 'hidden @5xl:table-cell',
        renderCell: (asset) => <Change percentage={asset.change1hPct} />,
    },
    {
        key: 'change24hPct',
        label: '24h',
        className: '',
        renderCell: (asset) => <Change percentage={asset.change24hPct} />,
    },
    {
        key: 'change7dPct',
        label: '7d',
        className: 'hidden @2xl:table-cell',
        renderCell: (asset) => <Change percentage={asset.change7dPct} />,
    },
    {
        key: 'volume24hUsd',
        label: 'Volume 24h',
        className: 'hidden @5xl:table-cell',
        renderCell: (asset) => formatCompactUsd(asset.volume24hUsd),
    },
    {
        key: 'marketCapUsd',
        label: 'Market cap',
        className: 'hidden @4xl:table-cell',
        renderCell: (asset) => formatCompactUsd(asset.marketCapUsd),
    },
    {
        key: 'openInterestUsd',
        label: 'Open interest',
        className: 'hidden @6xl:table-cell',
        renderCell: (asset) => formatCompactUsd(asset.openInterestUsd),
    },
    {
        key: 'openInterestChange24hPct',
        label: 'OI 24h',
        className: 'hidden @7xl:table-cell',
        renderCell: (asset) => <Change percentage={asset.openInterestChange24hPct} />,
    },
    {
        key: 'fundingRate8hPct',
        label: 'Funding 8h',
        className: 'hidden @7xl:table-cell',
        renderCell: (asset) =>
            asset.fundingRate8hPct === null
                ? formatSigned(null)
                : `${formatSigned(asset.fundingRate8hPct, FUNDING_DECIMALS)}%`,
    },
];

export const renderTrend = (asset: Asset): ReactNode => (
    <Sparkline values={asset.sparkline7d} width={112} height={28} isDirectional />
);
