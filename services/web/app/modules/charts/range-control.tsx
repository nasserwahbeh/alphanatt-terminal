import { SegmentedControl } from '~/components/segmented-control';
import { HISTORY_RANGES } from './chart-range';
import type { HistoryRange } from './chart-range';

interface RangeControlProps {
    value: HistoryRange;
    onValueChange: (range: HistoryRange) => void;
}

/** Choice of how much daily history a chart shows. */
export const RangeControl = ({ value, onValueChange }: RangeControlProps) => (
    <SegmentedControl
        label="Time range"
        value={value}
        options={HISTORY_RANGES}
        onValueChange={onValueChange}
    />
);
