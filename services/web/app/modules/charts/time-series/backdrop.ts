import type {
    AutoscaleInfo,
    IPrimitivePaneRenderer,
    IPrimitivePaneView,
    ISeriesPrimitive,
    Logical,
    SeriesAttachedParameter,
    Time,
} from 'lightweight-charts';
import { resolveColor } from '../palette';
import { toChartTime } from './chart-time-value';
import type { PlotPane } from './plot-spec';

type DrawTarget = Parameters<IPrimitivePaneRenderer['draw']>[0];

const BAND_OPACITY = 0.14;
const ZONE_OPACITY = 0.07;
const LEVEL_OPACITY = 0.7;
const LEVEL_DASH = [4, 4];

/** Draws a pane's bands, zones and levels underneath its series. */
export class Backdrop implements ISeriesPrimitive {
    #attachment: SeriesAttachedParameter<Time> | undefined;
    #pane: Pick<PlotPane, 'bands' | 'zones' | 'levels'> = {};
    readonly #views: readonly IPrimitivePaneView[] = [
        {
            zOrder: () => 'bottom',
            renderer: () => ({
                draw: (target) => {
                    this.#draw(target);
                },
            }),
        },
    ];

    attached(attachment: SeriesAttachedParameter<Time>): void {
        this.#attachment = attachment;
    }

    detached(): void {
        this.#attachment = undefined;
    }

    paneViews(): readonly IPrimitivePaneView[] {
        return this.#views;
    }

    autoscaleInfo(start: Logical, end: Logical): AutoscaleInfo | null {
        const visiblePoints = (this.#pane.bands ?? []).flatMap((band) =>
            band.points.slice(Math.max(0, Math.floor(start)), Math.max(0, Math.ceil(end)) + 1),
        );

        if (visiblePoints.length === 0) {
            return null;
        }

        return {
            priceRange: {
                minValue: Math.min(...visiblePoints.map((point) => point.low)),
                maxValue: Math.max(...visiblePoints.map((point) => point.high)),
            },
        };
    }

    update(pane: PlotPane): void {
        this.#pane = pane;
        this.#attachment?.requestUpdate();
    }

    #draw(target: DrawTarget): void {
        const attachment = this.#attachment;

        if (!attachment) {
            return;
        }

        const { series } = attachment;
        const timeScale = attachment.chart.timeScale();

        target.useMediaCoordinateSpace(({ context, mediaSize }) => {
            for (const zone of this.#pane.zones ?? []) {
                const top = series.priceToCoordinate(zone.to);
                const bottom = series.priceToCoordinate(zone.from);

                if (top !== null && bottom !== null) {
                    context.fillStyle = resolveColor(zone.color, ZONE_OPACITY);
                    context.fillRect(0, top, mediaSize.width, bottom - top);
                }
            }

            for (const band of this.#pane.bands ?? []) {
                const edges = band.points.flatMap((point) => {
                    const x = timeScale.timeToCoordinate(toChartTime(point.time));
                    const top = series.priceToCoordinate(point.high);
                    const bottom = series.priceToCoordinate(point.low);

                    return x === null || top === null || bottom === null
                        ? []
                        : [{ x, top, bottom }];
                });

                context.beginPath();

                for (const edge of edges) {
                    context.lineTo(edge.x, edge.top);
                }

                for (const edge of edges.toReversed()) {
                    context.lineTo(edge.x, edge.bottom);
                }

                context.closePath();
                context.fillStyle = resolveColor(band.color, BAND_OPACITY);
                context.fill();
            }

            context.setLineDash(LEVEL_DASH);

            for (const level of this.#pane.levels ?? []) {
                const y = series.priceToCoordinate(level.value);

                if (y !== null) {
                    context.beginPath();
                    context.moveTo(0, Math.round(y) + 0.5);
                    context.lineTo(mediaSize.width, Math.round(y) + 0.5);
                    context.strokeStyle = resolveColor(level.color, LEVEL_OPACITY);
                    context.stroke();
                }
            }
        });
    }
}
