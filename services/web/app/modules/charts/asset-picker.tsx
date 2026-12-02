import { ChevronDown } from 'lucide-react';
import { Popover } from 'radix-ui';
import { lazy, Suspense, useState } from 'react';
import { Button } from '~/components/button';

const loadAssetList = () => import('./asset-list');

/** Split out because the search box inside would push chart routes past their bundle budget. */
const AssetList = lazy(async () => ({ default: (await loadAssetList()).AssetList }));

interface AssetPickerProps {
    symbol: string;
    onSymbolChange: (symbol: string) => void;
}

/** Searchable choice of a tracked asset. */
export const AssetPicker = ({ symbol, onSymbolChange }: AssetPickerProps) => {
    const [isOpen, setIsOpen] = useState(false);

    return (
        <Popover.Root open={isOpen} onOpenChange={setIsOpen}>
            <Popover.Trigger asChild>
                <Button
                    aria-label={`Asset: ${symbol}`}
                    onPointerEnter={() => void loadAssetList()}
                    onFocus={() => void loadAssetList()}
                >
                    {symbol}
                    <ChevronDown className="text-aln-text-muted" aria-hidden />
                </Button>
            </Popover.Trigger>
            <Popover.Portal>
                <Popover.Content
                    aria-label="Choose an asset"
                    align="end"
                    sideOffset={8}
                    collisionPadding={16}
                    className="z-(--z-aln-dropdown) h-90 w-80 origin-(--radix-popover-content-transform-origin) overflow-hidden rounded-aln-panel bg-aln-raised shadow-aln-overlay motion-safe:data-[state=open]:animate-aln-overlay-in"
                >
                    <Suspense>
                        <AssetList
                            symbol={symbol}
                            onSelect={(next) => {
                                setIsOpen(false);
                                onSymbolChange(next);
                            }}
                        />
                    </Suspense>
                </Popover.Content>
            </Popover.Portal>
        </Popover.Root>
    );
};
