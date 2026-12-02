import { SegmentedControl } from '~/components/segmented-control';
import { formatCompactUsd, formatPrice, formatSignedPct } from '~/format';
import { revalidateOn } from '~/modules/charts/chart-range';
import { ChartNote, ChartReading, ChartScreen } from '~/modules/charts/chart-screen';
import { readCurrencyParam } from '~/modules/charts/chart-params.server';
import { OPTION_CURRENCIES } from '~/modules/charts/option-currencies';
import { formatExpiry } from '~/modules/charts/expiry-label';
import { StrikeLadder } from '~/modules/charts/gamma/strike-ladder';
import { getStrikeRow } from '~/modules/charts/gamma/strike-position';
import { MatrixPlot } from '~/modules/charts/matrix-plot';
import { cssColor } from '~/modules/charts/palette';
import { PlotRegion } from '~/modules/charts/plot-region';
import { RampKey } from '~/modules/charts/ramp-key';
import { divergingColor } from '~/modules/charts/ramps';
import { useSearchParamSetter } from '~/modules/charts/use-search-param';
import { describePage } from '~/page-meta';
import { market, readMarket } from '~/server/market';
import type { Route } from './+types/gex-heatmap';

export { RouteError as ErrorBoundary } from '~/components/route-error';

const TITLE = 'Gamma exposure';
const SUMMARY = 'Strikes where dealer hedging is likely to dampen or amplify a move.';
const EXTENT_PERCENTILE = 0.97;
const GAMMA_GRADIENT = `linear-gradient(to right, ${divergingColor(-1, 1)}, ${divergingColor(0, 1)}, ${divergingColor(1, 1)})`;

export const meta: Route.MetaFunction = ({ loaderData }) =>
    describePage({
        title: `${loaderData?.currency ?? 'Crypto'} gamma exposure`,
        description: SUMMARY,
    });

export const loader = ({ request }: Route.LoaderArgs) =>
    readMarket(
        market.GET('/v1/gamma-exposure', {
            params: { query: { currency: readCurrencyParam(request) } },
        }),
    );

export const shouldRevalidate = revalidateOn('currency');

const getMatrixExtent = (matrix: readonly (readonly number[])[]): number => {
    const magnitudes = matrix
        .flat()
        .map(Math.abs)
        .sort((left, right) => left - right);

    return magnitudes[Math.floor(magnitudes.length * EXTENT_PERCENTILE)] || 1;
};

export default function GammaExposureRoute({ loaderData: exposure }: Route.ComponentProps) {
    const setCurrency = useSearchParamSetter('currency');
    const strikes = exposure.strikes.toReversed();
    const matrix = exposure.matrix.toReversed();
    const prices = strikes.map((strike) => strike.strikeUsd);
    const extent = getMatrixExtent(matrix);
    const describeDistance = (priceUsd: number | null) =>
        priceUsd === null
            ? 'Outside the listed strikes'
            : `${formatSignedPct((priceUsd / exposure.spotUsd - 1) * 100)} from spot`;
    const isDampening = exposure.netGammaUsd >= 0;

    const landmarks = [
        { label: `Spot ${formatPrice(exposure.spotUsd)}`, priceUsd: exposure.spotUsd },
        ...(exposure.gammaFlipUsd === null
            ? []
            : [
                  {
                      label: `Flip ${formatPrice(exposure.gammaFlipUsd)}`,
                      priceUsd: exposure.gammaFlipUsd,
                  },
              ]),
    ];

    return (
        <ChartScreen
            title={TITLE}
            summary={SUMMARY}
            controls={
                <SegmentedControl
                    label="Underlying"
                    value={exposure.currency}
                    options={OPTION_CURRENCIES}
                    onValueChange={setCurrency}
                />
            }
            readings={
                <>
                    <ChartReading
                        label="Net gamma, per 1% move"
                        value={formatCompactUsd(exposure.netGammaUsd)}
                        tone={isDampening ? 'up' : 'down'}
                        detail={isDampening ? 'Hedging dampens moves' : 'Hedging amplifies moves'}
                    />
                    <ChartReading
                        label="Spot"
                        value={formatPrice(exposure.spotUsd)}
                        detail={exposure.currency}
                    />
                    <ChartReading
                        label="Gamma flip"
                        value={formatPrice(exposure.gammaFlipUsd)}
                        detail={describeDistance(exposure.gammaFlipUsd)}
                    />
                    <ChartReading
                        label="Call wall"
                        value={formatPrice(exposure.callWallUsd)}
                        detail={describeDistance(exposure.callWallUsd)}
                    />
                    <ChartReading
                        label="Put wall"
                        value={formatPrice(exposure.putWallUsd)}
                        detail={describeDistance(exposure.putWallUsd)}
                    />
                </>
            }
            notes={
                <>
                    <ChartNote title="How to read it">
                        <p>
                            Gamma is how fast an option’s exposure changes as price moves. Dealers
                            who sold options trade the underlying to stay hedged. Where net gamma is
                            positive they sell rallies and buy dips, which calms price. Where it is
                            negative they chase, which speeds it up.
                        </p>
                        <p>
                            The flip is the price where the total changes sign. The walls are the
                            strikes with the most call and put gamma.
                        </p>
                    </ChartNote>
                    <ChartNote title="Method">
                        <p>
                            Black-Scholes gamma from each Deribit option’s mark volatility, times
                            open interest, expressed as the dollars dealers would trade for a 1%
                            move. Calls count as positive and puts as negative.
                        </p>
                    </ChartNote>
                    <ChartNote title="Limits">
                        <p>
                            The sign rests on a convention: dealers are long calls and short puts.
                            Nobody publishes who holds which side, and in crypto the convention can
                            be wrong. Other venues are not included.
                        </p>
                    </ChartNote>
                </>
            }
        >
            <div className="grid min-h-0 gap-px bg-aln-line lg:grid-cols-2">
                <PlotRegion
                    title="By strike"
                    detail="All expiries"
                    aside={
                        <ul className="flex gap-4 text-aln-footnote text-aln-text-muted">
                            {(
                                [
                                    ['Puts', cssColor('down')],
                                    ['Calls', cssColor('up')],
                                    ['Net', 'var(--color-aln-text)'],
                                ] as const
                            ).map(([name, color]) => (
                                <li key={name} className="flex items-center gap-2">
                                    <span
                                        aria-hidden
                                        className="size-2"
                                        style={{ backgroundColor: color }}
                                    />
                                    {name}
                                </li>
                            ))}
                        </ul>
                    }
                    className="h-150 lg:h-auto"
                >
                    <StrikeLadder
                        strikes={strikes}
                        landmarks={landmarks}
                        currency={exposure.currency}
                    />
                </PlotRegion>
                <PlotRegion
                    title="By strike and expiry"
                    aside={
                        <RampKey
                            gradient={GAMMA_GRADIENT}
                            lowLabel={`−${formatCompactUsd(extent)}`}
                            highLabel={formatCompactUsd(extent)}
                        />
                    }
                    className="h-150 lg:h-auto"
                >
                    <MatrixPlot
                        label={`${exposure.currency} net gamma by strike and expiry`}
                        rows={strikes.map((strike) => ({
                            key: String(strike.strikeUsd),
                            label: formatPrice(strike.strikeUsd),
                        }))}
                        columns={exposure.expiries.map((expiry) => ({
                            key: expiry.expiry,
                            label: formatExpiry(expiry.expiry),
                        }))}
                        values={matrix}
                        getColor={(value) => divergingColor(value, extent)}
                        formatValue={formatCompactUsd}
                        markers={[{ row: getStrikeRow(prices, exposure.spotUsd), label: 'Spot' }]}
                    />
                </PlotRegion>
            </div>
        </ChartScreen>
    );
}
