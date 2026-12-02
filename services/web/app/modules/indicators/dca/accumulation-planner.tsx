import type { DcaValuation } from '@alphanatt/market-sdk';
import { useState } from 'react';
import { SegmentedControl } from '~/components/segmented-control';
import { formatPrice, formatSignedPct } from '~/format';
import { getContributionMultiple, simulateAccumulation } from './accumulation';
import type { AccumulationResult } from './accumulation';

const DEFAULT_BASE_USD = 100;
const MAX_BASE_USD = 1_000_000;
const COIN_DECIMALS = 4;

const FREQUENCIES = [
    { value: '7', label: 'Weekly' },
    { value: '14', label: 'Biweekly' },
    { value: '30', label: 'Monthly' },
] as const;

const SPANS = [
    { value: '1', label: '1Y' },
    { value: '2', label: '2Y' },
    { value: '4', label: '4Y' },
] as const;

const dollars = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
});

interface ComparisonRow {
    label: string;
    render: (result: AccumulationResult) => string;
}

const COMPARISON_ROWS: readonly ComparisonRow[] = [
    { label: 'Invested', render: (result) => dollars.format(result.investedUsd) },
    { label: 'Bitcoin bought', render: (result) => result.coins.toFixed(COIN_DECIMALS) },
    { label: 'Average cost', render: (result) => formatPrice(result.averageCostUsd) },
    { label: 'Worth today', render: (result) => dollars.format(result.valueUsd) },
    { label: 'Return', render: (result) => formatSignedPct(result.returnPct) },
];

/** Sizes the next purchase and replays the rule against buying a fixed amount. */
export const AccumulationPlanner = ({ valuation }: { valuation: DcaValuation }) => {
    const [amount, setAmount] = useState(String(DEFAULT_BASE_USD));
    const [everyDays, setEveryDays] = useState<(typeof FREQUENCIES)[number]['value']>('7');
    const [years, setYears] = useState<(typeof SPANS)[number]['value']>('2');
    const baseUsd = Math.min(MAX_BASE_USD, Math.max(0, Number(amount) || 0));
    const plan = { baseUsd, everyDays: Number(everyDays), years: Number(years) };

    const fixed = simulateAccumulation(valuation.history, plan, () => 1);
    const weighted = simulateAccumulation(valuation.history, plan, (day) =>
        getContributionMultiple(day.zScore),
    );

    return (
        <div className="grid content-start gap-6 p-4">
            <div className="grid gap-4">
                <h2 className="font-medium">Your next purchase</h2>
                <div className="grid items-end gap-2 sm:grid-cols-[1fr_auto]">
                    <label className="grid gap-1">
                        <span className="text-aln-footnote text-aln-text-muted">
                            Usual amount, USD
                        </span>
                        <input
                            type="number"
                            inputMode="decimal"
                            min={0}
                            max={MAX_BASE_USD}
                            value={amount}
                            onChange={(event) => {
                                setAmount(event.target.value);
                            }}
                            className="h-8 w-full rounded-aln-control border border-aln-outline bg-aln-canvas px-3 tabular-nums pointer-coarse:h-10"
                        />
                    </label>
                    <SegmentedControl
                        label="How often you buy"
                        value={everyDays}
                        options={FREQUENCIES}
                        onValueChange={setEveryDays}
                    />
                </div>
                <output className="grid rounded-aln-control bg-aln-raised p-3">
                    <span className="text-aln-footnote text-aln-text-muted">Suggested today</span>
                    <span className="text-aln-headline font-semibold">
                        {dollars.format(baseUsd * valuation.multiplier)}
                    </span>
                    <span className="text-aln-footnote text-aln-text-secondary">
                        {valuation.multiplier.toFixed(2)} times your usual amount
                    </span>
                </output>
            </div>

            <div className="grid gap-3">
                <div className="flex items-center justify-between">
                    <h2 className="font-medium">If you had followed it</h2>
                    <SegmentedControl
                        label="Simulated period"
                        value={years}
                        options={SPANS}
                        onValueChange={setYears}
                    />
                </div>
                <table className="w-full text-end">
                    <thead className="text-aln-footnote text-aln-text-muted">
                        <tr className="[&>th]:pb-2 [&>th]:font-normal">
                            <td />
                            <th scope="col">Fixed</th>
                            <th scope="col">Weighted</th>
                        </tr>
                    </thead>
                    <tbody>
                        {COMPARISON_ROWS.map((row) => (
                            <tr
                                key={row.label}
                                className="[&>*]:border-t [&>*]:border-aln-line [&>*]:py-2"
                            >
                                <th
                                    scope="row"
                                    className="text-start font-normal text-aln-text-secondary"
                                >
                                    {row.label}
                                </th>
                                <td>{row.render(fixed)}</td>
                                <td className="font-medium">{row.render(weighted)}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
                <p className="text-aln-footnote text-pretty text-aln-text-muted">
                    Weighting changes how much goes in, so compare average cost and return rather
                    than worth. Fees and taxes are left out.
                </p>
            </div>
        </div>
    );
};
