import type {
    AutoscaleInfo,
    IPrimitivePaneRenderer,
    IPrimitivePaneView,
    ISeriesPrimitive,
    Logical,
    SeriesAttachedParameter,
    Time,
} from 'lightweight-charts';
import { RAMP_BYTES, rampColor } from '../ramps';
import { paintDensity } from './density';
import type { DensityGrid } from './density';

type DrawTarget = Parameters<IPrimitivePaneRenderer['draw']>[0];

const PROFILE_SHARE = 0.12;
const PROFILE_MAX_WIDTH = 140;
const BYTE_MAX = 255;

/** Brands a candle index as the library's nominal logical coordinate, which has no constructor. */
const toLogical = (index: number): Logical => index as Logical;

/** Heatmap of open liquidation levels behind the candles, with the surviving profile at the edge. */
export class DensityDrawing implements ISeriesPrimitive {
    readonly #grid: DensityGrid;
    readonly #profile: readonly number[];
    readonly #columnCount: number;
    #attachment: SeriesAttachedParameter<Time> | undefined;
    #bitmap: HTMLCanvasElement | undefined;
    #threshold = 0;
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

    constructor(grid: DensityGrid, profile: readonly number[]) {
        this.#grid = grid;
        this.#profile = profile;
        this.#columnCount = grid.cells.length / grid.bucketCount;
    }

    attached(attachment: SeriesAttachedParameter<Time>): void {
        this.#attachment = attachment;
        this.#paint();
    }

    detached(): void {
        this.#attachment = undefined;
    }

    paneViews(): readonly IPrimitivePaneView[] {
        return this.#views;
    }

    autoscaleInfo(): AutoscaleInfo {
        const { priceMinUsd, priceStepUsd, bucketCount } = this.#grid;

        return {
            priceRange: {
                minValue: priceMinUsd,
                maxValue: priceMinUsd + priceStepUsd * (bucketCount - 1),
            },
        };
    }

    /** Hides cells weaker than `intensity`, from 0 to 100. */
    setThreshold(intensity: number): void {
        this.#threshold = (intensity / 100) * BYTE_MAX;

        if (this.#attachment) {
            this.#paint();
            this.#attachment.requestUpdate();
        }
    }

    #paint(): void {
        const canvas = this.#bitmap ?? document.createElement('canvas');

        canvas.width = this.#columnCount;
        canvas.height = this.#grid.bucketCount;
        canvas
            .getContext('2d')
            ?.putImageData(
                new ImageData(
                    paintDensity(this.#grid, RAMP_BYTES, this.#threshold),
                    this.#columnCount,
                    this.#grid.bucketCount,
                ),
                0,
                0,
            );
        this.#bitmap = canvas;
    }

    #draw(target: DrawTarget): void {
        const bitmap = this.#bitmap;
        const attachment = this.#attachment;

        if (!bitmap || !attachment) {
            return;
        }

        const { priceMinUsd, priceStepUsd, bucketCount } = this.#grid;
        const timeScale = attachment.chart.timeScale();
        const firstX = timeScale.logicalToCoordinate(toLogical(0));
        const lastX = timeScale.logicalToCoordinate(toLogical(this.#columnCount - 1));
        const getY = (bucket: number) =>
            attachment.series.priceToCoordinate(priceMinUsd + priceStepUsd * bucket);
        const top = getY(bucketCount - 0.5);
        const bottom = getY(-0.5);

        if (firstX === null || lastX === null || top === null || bottom === null) {
            return;
        }

        const barWidth = (lastX - firstX) / (this.#columnCount - 1);
        const height = bottom - top;

        target.useMediaCoordinateSpace(({ context, mediaSize }) => {
            const profileWidth = Math.min(PROFILE_MAX_WIDTH, mediaSize.width * PROFILE_SHARE);
            const endX = lastX + barWidth / 2;

            context.imageSmoothingEnabled = false;
            context.drawImage(
                bitmap,
                firstX - barWidth / 2,
                top,
                barWidth * this.#columnCount,
                height,
            );

            if (endX < mediaSize.width) {
                context.globalAlpha = 0.45;
                context.drawImage(
                    bitmap,
                    this.#columnCount - 1,
                    0,
                    1,
                    bucketCount,
                    endX,
                    top,
                    mediaSize.width - endX,
                    height,
                );
                context.globalAlpha = 1;
            }

            this.#profile.forEach((intensity, bucket) => {
                const y = getY(bucket + 0.5);

                if (y === null || intensity <= 0) {
                    return;
                }

                const width = (intensity / 100) * profileWidth;

                context.fillStyle = rampColor(0.35 + (intensity / 100) * 0.65);
                context.fillRect(
                    mediaSize.width - width,
                    y,
                    width,
                    Math.max(1, height / bucketCount - 0.5),
                );
            });
        });
    }
}
