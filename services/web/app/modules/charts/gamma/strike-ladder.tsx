import type { GammaExposure } from '@alphanatt/market-sdk';
import { useState } from 'react';
import type { KeyboardEvent, PointerEvent } from 'react';
import { formatCompactUsd, formatPrice } from '~/format';
import { useElementSize } from '../use-element-size';
import { getStrikeRow } from './strike-position';

const MARGIN = { top: 32, end: 64, bottom: 28, start: 16 };
const PIXELS_PER_LABEL = 28;
const MAX_BAR_HEIGHT = 16;
const NET_MARKER_WIDTH = 3;

interface StrikeLadderProps {
    /** Highest strike first. */
    strikes: GammaExposure['strikes'];
    /** Prices worth pointing out on the ladder. */
    landmarks: readonly { label: string; priceUsd: number }[];
    currency: string;
}

/** Call gamma to the right and put gamma to the left of a centre line, per strike. */
export const StrikeLadder = ({ strikes, landmarks, currency }: StrikeLadderProps) => {
    const [ref, { width, height }] = useElementSize<HTMLDivElement>();
    const [hoveredRow, setHoveredRow] = useState<number | null>(null);

    const plotWidth = Math.max(0, width - MARGIN.start - MARGIN.end);
    const plotHeight = Math.max(0, height - MARGIN.top - MARGIN.bottom);
    const rowHeight = plotHeight / strikes.length;
    const barHeight = Math.min(MAX_BAR_HEIGHT, Math.max(1, rowHeight - 2));
    const labelEvery = Math.max(1, Math.ceil(PIXELS_PER_LABEL / rowHeight));
    const centerX = plotWidth / 2;
    const extent = Math.max(
        ...strikes.map((strike) => Math.max(strike.callGammaUsd, Math.abs(strike.putGammaUsd))),
    );
    const toLength = (gammaUsd: number) => (Math.abs(gammaUsd) / extent) * centerX;
    const prices = strikes.map((strike) => strike.strikeUsd);
    const hovered = hoveredRow === null ? undefined : strikes[hoveredRow];
    const readout = hovered
        ? `${formatPrice(hovered.strikeUsd)}: calls ${formatCompactUsd(hovered.callGammaUsd)}, puts ${formatCompactUsd(hovered.putGammaUsd)}, net ${formatCompactUsd(hovered.netGammaUsd)}`
        : 'Point at a strike to read it';

    const readPointer = (event: PointerEvent<HTMLDivElement>) => {
        const offset = event.clientY - event.currentTarget.getBoundingClientRect().top;
        const row = Math.floor((offset - MARGIN.top) / rowHeight);

        setHoveredRow(row >= 0 && row < strikes.length ? row : null);
    };

    const onKeyDown = (event: KeyboardEvent) => {
        const step = { ArrowUp: -1, ArrowDown: 1 }[event.key];

        if (step) {
            event.preventDefault();

            const origin = hoveredRow ?? Math.floor(strikes.length / 2);

            setHoveredRow(Math.min(strikes.length - 1, Math.max(0, origin + step)));
        }
    };

    return (
        <div
            ref={ref}
            role="slider"
            tabIndex={0}
            aria-orientation="vertical"
            aria-label={`${currency} gamma exposure by strike`}
            aria-valuemin={0}
            aria-valuemax={strikes.length - 1}
            aria-valuenow={strikes.length - 1 - (hoveredRow ?? 0)}
            aria-valuetext={readout}
            onPointerDown={readPointer}
            onPointerMove={readPointer}
            onPointerLeave={(event) => {
                // A finger leaves as soon as it lifts. The reading it picked stays.
                if (event.pointerType !== 'touch') {
                    setHoveredRow(null);
                }
            }}
            onKeyDown={onKeyDown}
            className="relative size-full min-h-0 touch-pan-y -outline-offset-2"
        >
            <p
                aria-hidden
                data-numeric
                className="absolute start-4 top-2 text-aln-footnote text-aln-text-secondary"
            >
                {readout}
            </p>

            {plotWidth > 0 && plotHeight > 0 && (
                <svg aria-hidden width={width} height={height} className="absolute inset-0">
                    <g transform={`translate(${MARGIN.start} ${MARGIN.top})`}>
                        {hoveredRow !== null && (
                            <rect
                                y={hoveredRow * rowHeight}
                                width={plotWidth}
                                height={rowHeight}
                                className="fill-aln-hover"
                            />
                        )}

                        {strikes.map((strike, row) => {
                            const y = row * rowHeight + (rowHeight - barHeight) / 2;

                            return (
                                <g key={strike.strikeUsd}>
                                    <rect
                                        x={centerX}
                                        y={y}
                                        width={toLength(strike.callGammaUsd)}
                                        height={barHeight}
                                        className="fill-aln-up"
                                    />
                                    <rect
                                        x={centerX - toLength(strike.putGammaUsd)}
                                        y={y}
                                        width={toLength(strike.putGammaUsd)}
                                        height={barHeight}
                                        className="fill-aln-down"
                                    />
                                    <rect
                                        x={
                                            centerX +
                                            (strike.netGammaUsd / extent) * centerX -
                                            NET_MARKER_WIDTH / 2
                                        }
                                        y={y - 1}
                                        width={NET_MARKER_WIDTH}
                                        height={barHeight + 2}
                                        strokeWidth={1}
                                        className="fill-aln-text stroke-aln-canvas"
                                    />
                                </g>
                            );
                        })}

                        <line
                            x1={centerX}
                            x2={centerX}
                            y2={plotHeight}
                            className="stroke-aln-outline"
                        />

                        {landmarks.map((landmark) => (
                            <g
                                key={landmark.label}
                                transform={`translate(0 ${(getStrikeRow(prices, landmark.priceUsd) + 0.5) * rowHeight})`}
                            >
                                <line
                                    x2={plotWidth}
                                    className="stroke-aln-text-secondary"
                                    strokeDasharray="4 4"
                                />
                                <text
                                    x={plotWidth}
                                    y={-4}
                                    textAnchor="end"
                                    className="fill-aln-text stroke-aln-canvas text-aln-caption font-medium"
                                    strokeWidth={3}
                                    paintOrder="stroke"
                                >
                                    {landmark.label}
                                </text>
                            </g>
                        ))}

                        <g data-numeric className="fill-aln-text-muted text-aln-caption">
                            {strikes.map(
                                (strike, row) =>
                                    row % labelEvery === Math.floor(labelEvery / 2) && (
                                        <text
                                            key={strike.strikeUsd}
                                            x={plotWidth + 8}
                                            y={(row + 0.5) * rowHeight}
                                            dominantBaseline="middle"
                                        >
                                            {formatPrice(strike.strikeUsd)}
                                        </text>
                                    ),
                            )}
                            <text y={plotHeight + 18}>−{formatCompactUsd(extent)}</text>
                            <text x={centerX} y={plotHeight + 18} textAnchor="middle">
                                0
                            </text>
                            <text x={plotWidth} y={plotHeight + 18} textAnchor="end">
                                {formatCompactUsd(extent)}
                            </text>
                        </g>
                    </g>
                </svg>
            )}
        </div>
    );
};
