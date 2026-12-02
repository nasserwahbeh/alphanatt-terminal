import { useState } from 'react';
import type { KeyboardEvent, PointerEvent } from 'react';
import { useElementSize } from './use-element-size';

const MARGIN = { top: 32, end: 64, bottom: 28, start: 16 };
const PIXELS_PER_ROW_LABEL = 28;
const PIXELS_PER_COLUMN_LABEL = 64;
const CELL_GAP = 1;

interface MatrixAxisItem {
    key: string;
    label: string;
    /** Whether the axis may print the label. Defaults to every few items, as space allows. */
    isTick?: boolean;
}

interface MatrixMarker {
    /** Fractional row index the line crosses. */
    row: number;
    label: string;
}

interface MatrixPlotProps {
    /** What the matrix shows, read by assistive technology. */
    label: string;
    /** Top to bottom. */
    rows: readonly MatrixAxisItem[];
    columns: readonly MatrixAxisItem[];
    /** `[row][column]`, `null` where nothing is listed. */
    values: readonly (readonly (number | null)[])[];
    getColor: (value: number) => string;
    formatValue: (value: number) => string;
    markers?: readonly MatrixMarker[];
}

interface MatrixCell {
    row: number;
    column: number;
}

const ARROW_STEPS: Record<string, MatrixCell> = {
    ArrowUp: { row: -1, column: 0 },
    ArrowDown: { row: 1, column: 0 },
    ArrowLeft: { row: 0, column: -1 },
    ArrowRight: { row: 0, column: 1 },
};

const clampIndex = (index: number, count: number) => Math.min(count - 1, Math.max(0, index));

/** Colour-coded grid of one quantity over two ordered axes. */
export const MatrixPlot = ({
    label,
    rows,
    columns,
    values,
    getColor,
    formatValue,
    markers = [],
}: MatrixPlotProps) => {
    const [ref, { width, height }] = useElementSize<HTMLDivElement>();
    const [cell, setCell] = useState<MatrixCell | null>(null);

    const plotWidth = Math.max(0, width - MARGIN.start - MARGIN.end);
    const plotHeight = Math.max(0, height - MARGIN.top - MARGIN.bottom);
    const cellWidth = plotWidth / columns.length;
    const cellHeight = plotHeight / rows.length;
    const rowLabelEvery = Math.max(1, Math.ceil(PIXELS_PER_ROW_LABEL / cellHeight));
    const columnLabelEvery = Math.max(1, Math.ceil(PIXELS_PER_COLUMN_LABEL / cellWidth));
    const rowGap = cellHeight > 6 ? CELL_GAP : 0;

    const value = cell ? values[cell.row]?.[cell.column] : undefined;
    const readout = cell
        ? `${rows[cell.row]?.label ?? ''}, ${columns[cell.column]?.label ?? ''}: ${
              value === null || value === undefined ? 'not listed' : formatValue(value)
          }`
        : 'Point at a cell to read it';

    const readPointer = (event: PointerEvent<HTMLDivElement>) => {
        const bounds = event.currentTarget.getBoundingClientRect();
        const column = Math.floor((event.clientX - bounds.left - MARGIN.start) / cellWidth);
        const row = Math.floor((event.clientY - bounds.top - MARGIN.top) / cellHeight);
        const isInside = column >= 0 && column < columns.length && row >= 0 && row < rows.length;

        setCell(isInside ? { row, column } : null);
    };

    const onKeyDown = (event: KeyboardEvent) => {
        const step = ARROW_STEPS[event.key];

        if (!step) {
            return;
        }

        event.preventDefault();

        const origin = cell ?? { row: Math.floor(rows.length / 2), column: 0 };

        setCell({
            row: clampIndex(origin.row + step.row, rows.length),
            column: clampIndex(origin.column + step.column, columns.length),
        });
    };

    return (
        <div
            ref={ref}
            role="slider"
            tabIndex={0}
            aria-label={label}
            aria-valuemin={0}
            aria-valuemax={rows.length * columns.length - 1}
            aria-valuenow={cell ? cell.row * columns.length + cell.column : 0}
            aria-valuetext={readout}
            onPointerDown={readPointer}
            onPointerMove={readPointer}
            onPointerLeave={(event) => {
                // A finger leaves as soon as it lifts. The reading it picked stays.
                if (event.pointerType !== 'touch') {
                    setCell(null);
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
                        {values.map((rowValues, row) =>
                            rowValues.map((entry, column) =>
                                entry === null ? null : (
                                    <rect
                                        key={`${rows[row]?.key ?? row}-${columns[column]?.key ?? column}`}
                                        x={column * cellWidth}
                                        y={row * cellHeight}
                                        width={Math.max(0, cellWidth - CELL_GAP)}
                                        height={Math.max(0.5, cellHeight - rowGap)}
                                        style={{ fill: getColor(entry) }}
                                    />
                                ),
                            ),
                        )}

                        {cell && (
                            <rect
                                x={cell.column * cellWidth}
                                y={cell.row * cellHeight}
                                width={cellWidth - CELL_GAP}
                                height={cellHeight}
                                fill="none"
                                strokeWidth={2}
                                className="stroke-aln-text"
                            />
                        )}

                        {markers.map((marker) => (
                            <g
                                key={marker.label}
                                transform={`translate(0 ${(marker.row + 0.5) * cellHeight})`}
                            >
                                <line x2={plotWidth} className="stroke-aln-text" strokeWidth={1} />
                                <text
                                    x={plotWidth - 4}
                                    y={-4}
                                    textAnchor="end"
                                    className="fill-aln-text stroke-aln-canvas text-aln-caption font-medium"
                                    strokeWidth={3}
                                    paintOrder="stroke"
                                >
                                    {marker.label}
                                </text>
                            </g>
                        ))}

                        <g data-numeric className="fill-aln-text-muted text-aln-caption">
                            {rows.map(
                                (row, position) =>
                                    (row.isTick ??
                                        position % rowLabelEvery ===
                                            Math.floor(rowLabelEvery / 2)) && (
                                        <text
                                            key={row.key}
                                            x={plotWidth + 8}
                                            y={(position + 0.5) * cellHeight}
                                            dominantBaseline="middle"
                                        >
                                            {row.label}
                                        </text>
                                    ),
                            )}
                            {columns.map(
                                (column, position) =>
                                    position % columnLabelEvery === 0 && (
                                        <text
                                            key={column.key}
                                            x={position === 0 ? 0 : (position + 0.5) * cellWidth}
                                            y={plotHeight + 18}
                                            textAnchor={position === 0 ? 'start' : 'middle'}
                                        >
                                            {column.label}
                                        </text>
                                    ),
                            )}
                        </g>
                    </g>
                </svg>
            )}
        </div>
    );
};
