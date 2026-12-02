import {
    Activity,
    CalendarDays,
    ChartCandlestick,
    Flame,
    Gauge,
    Grid3x3,
    Sigma,
    TrendingUp,
    UsersRound,
    Waves,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

export type ChartGroup = 'Price' | 'Derivatives' | 'Cycle' | 'Momentum';

export interface ChartEntry {
    path: string;
    title: string;
    /** One sentence saying what the chart answers. */
    summary: string;
    group: ChartGroup;
    Icon: LucideIcon;
}

export const CHART_GROUPS: readonly ChartGroup[] = ['Price', 'Derivatives', 'Momentum', 'Cycle'];

export const CHARTS: readonly ChartEntry[] = [
    {
        path: '/charts/price',
        title: 'Price',
        summary: 'Candles and volume for every tracked asset, from one hour to one week.',
        group: 'Price',
        Icon: ChartCandlestick,
    },
    {
        path: '/charts/liquidation',
        title: 'Liquidation map',
        summary: 'Where leveraged positions opened over the range would be forced to close.',
        group: 'Derivatives',
        Icon: Flame,
    },
    {
        path: '/charts/iv-heatmap',
        title: 'Volatility surface',
        summary: 'What Deribit options imply about future movement, by strike and expiry.',
        group: 'Derivatives',
        Icon: Waves,
    },
    {
        path: '/charts/gex-heatmap',
        title: 'Gamma exposure',
        summary: 'Strikes where dealer hedging is likely to dampen or amplify a move.',
        group: 'Derivatives',
        Icon: Grid3x3,
    },
    {
        path: '/charts/market-regime',
        title: 'Market regime',
        summary: 'Whether Bitcoin is trending or reverting, from ten statistical tests.',
        group: 'Momentum',
        Icon: Activity,
    },
    {
        path: '/charts/crypto-breadth',
        title: 'Market breadth',
        summary: 'How many assets trade above their 50 and 200 day averages.',
        group: 'Momentum',
        Icon: UsersRound,
    },
    {
        path: '/charts/vams',
        title: 'Volatility-adjusted momentum',
        summary: 'Momentum per unit of risk, with a probable trading range.',
        group: 'Momentum',
        Icon: TrendingUp,
    },
    {
        path: '/charts/vwap-momentum',
        title: 'VWAP momentum',
        summary: 'How stretched price is from its 155 day volume-weighted average.',
        group: 'Momentum',
        Icon: Gauge,
    },
    {
        path: '/charts/seasonality',
        title: 'Seasonality',
        summary: 'Returns by month and weekday across every year of history.',
        group: 'Cycle',
        Icon: CalendarDays,
    },
    {
        path: '/charts/power-law',
        title: 'Power law',
        summary: 'Bitcoin against its long-run log-log trend, and how far it has strayed.',
        group: 'Cycle',
        Icon: Sigma,
    },
];
