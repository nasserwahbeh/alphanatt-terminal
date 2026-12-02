import { useQuery } from '@tanstack/react-query';
import { Command } from 'cmdk';
import { ChartCandlestick, PiggyBank } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Dialog } from 'radix-ui';
import { useNavigate } from 'react-router';
import { CHARTS } from '~/modules/charts/catalog';
import { assetsQuery } from '~/modules/markets/assets-query';
import { scoreMatch } from './score-match';

const GROUP_CLASSES =
    '[&_[cmdk-group-heading]]:px-3 [&_[cmdk-group-heading]]:py-2 [&_[cmdk-group-heading]]:text-aln-footnote [&_[cmdk-group-heading]]:text-aln-text-muted';

interface CommandSearchProps {
    isOpen: boolean;
    onOpenChange: (isOpen: boolean) => void;
}

interface SearchItemProps {
    title: string;
    detail: string;
    /** Text the query is matched against. */
    searchText: string;
    Icon: LucideIcon;
    onSelect: () => void;
}

const SearchItem = ({ title, detail, searchText, Icon, onSelect }: SearchItemProps) => (
    <Command.Item
        value={searchText}
        onSelect={onSelect}
        className="grid h-10 cursor-pointer grid-cols-[auto_auto_1fr] items-center gap-3 rounded-aln-control px-3 data-[selected=true]:bg-aln-hover pointer-coarse:h-12"
    >
        <Icon className="size-4 text-aln-text-muted" aria-hidden />
        <span className="font-medium">{title}</span>
        <span className="truncate text-aln-text-muted">{detail}</span>
    </Command.Item>
);

/** Keyboard-first jump to any asset, chart or indicator. */
export const CommandSearch = ({ isOpen, onOpenChange }: CommandSearchProps) => {
    const navigate = useNavigate();
    const { data: assetList } = useQuery({ ...assetsQuery, enabled: isOpen });

    const openPath = (path: string) => {
        onOpenChange(false);
        void navigate(path, { viewTransition: true });
    };

    return (
        <Dialog.Root open={isOpen} onOpenChange={onOpenChange}>
            <Dialog.Portal>
                <Dialog.Overlay className="fixed inset-0 z-(--z-aln-modal) bg-aln-scrim motion-safe:data-[state=open]:animate-aln-fade-in" />
                <Dialog.Content
                    aria-describedby={undefined}
                    className="fixed inset-x-4 top-24 z-(--z-aln-modal) mx-auto max-w-xl origin-top overflow-hidden rounded-aln-sheet bg-aln-raised shadow-aln-overlay motion-safe:data-[state=open]:animate-aln-overlay-in max-sm:top-4"
                >
                    <Dialog.Title className="sr-only">Search</Dialog.Title>
                    <Command loop label="Search" filter={scoreMatch}>
                        <Command.Input
                            placeholder="Search assets, charts and indicators"
                            className="h-12 w-full border-b border-aln-line bg-transparent px-4 text-aln-reading outline-none placeholder:text-aln-text-muted"
                        />
                        <Command.List className="max-h-96 overflow-y-auto p-2">
                            <Command.Empty className="p-8 text-center text-aln-text-secondary">
                                Nothing matches. Try a symbol such as BTC.
                            </Command.Empty>
                            <Command.Group heading="Charts" className={GROUP_CLASSES}>
                                {CHARTS.map((chart) => (
                                    <SearchItem
                                        key={chart.path}
                                        title={chart.title}
                                        detail={chart.summary}
                                        searchText={chart.title}
                                        Icon={chart.Icon}
                                        onSelect={() => {
                                            openPath(chart.path);
                                        }}
                                    />
                                ))}
                            </Command.Group>
                            <Command.Group heading="Indicators" className={GROUP_CLASSES}>
                                <SearchItem
                                    title="DCA valuation"
                                    detail="How much to accumulate at today's price"
                                    searchText="DCA valuation"
                                    Icon={PiggyBank}
                                    onSelect={() => {
                                        openPath('/indicators/dca');
                                    }}
                                />
                            </Command.Group>
                            <Command.Group heading="Assets" className={GROUP_CLASSES}>
                                {assetList?.assets.map((asset) => (
                                    <SearchItem
                                        key={asset.symbol}
                                        title={asset.symbol}
                                        detail={asset.name}
                                        searchText={`${asset.symbol} ${asset.name}`}
                                        Icon={ChartCandlestick}
                                        onSelect={() => {
                                            openPath(`/charts/price/${asset.symbol}`);
                                        }}
                                    />
                                ))}
                            </Command.Group>
                        </Command.List>
                    </Command>
                </Dialog.Content>
            </Dialog.Portal>
        </Dialog.Root>
    );
};
