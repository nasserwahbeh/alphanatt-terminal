import { useQuery } from '@tanstack/react-query';
import { Command } from 'cmdk';
import { Check } from 'lucide-react';
import { Change } from '~/components/change';
import { scoreMatch } from '~/components/score-match';
import { assetsQuery } from '~/modules/markets/assets-query';

interface AssetListProps {
    symbol: string;
    onSelect: (symbol: string) => void;
}

const describeEmptyList = (isLoaded: boolean, isError: boolean): string => {
    if (isLoaded) {
        return 'No asset matches. Try a symbol such as BTC.';
    }

    return isError ? 'The list could not be loaded. Close it and try again.' : 'Loading assets';
};

/** Every tracked asset, filtered by what is typed. */
export const AssetList = ({ symbol, onSelect }: AssetListProps) => {
    const { data: assetList, isError } = useQuery(assetsQuery);

    return (
        <Command loop label="Find an asset" filter={scoreMatch}>
            <Command.Input
                placeholder="Find an asset"
                className="h-10 w-full border-b border-aln-line bg-transparent px-3 outline-none placeholder:text-aln-text-muted"
            />
            <Command.List className="h-80 overflow-y-auto p-1">
                <Command.Empty className="p-6 text-center text-aln-text-secondary">
                    {describeEmptyList(assetList !== undefined, isError)}
                </Command.Empty>
                {assetList?.assets.map((asset) => (
                    <Command.Item
                        key={asset.symbol}
                        value={`${asset.symbol} ${asset.name}`}
                        onSelect={() => {
                            onSelect(asset.symbol);
                        }}
                        className="grid h-9 cursor-pointer grid-cols-[1rem_4rem_1fr_auto] items-center gap-2 rounded-aln-control px-2 data-[selected=true]:bg-aln-hover pointer-coarse:h-11"
                    >
                        {asset.symbol === symbol ? (
                            <Check className="size-4" aria-label="Selected" />
                        ) : (
                            <span />
                        )}
                        <span className="truncate font-medium">{asset.symbol}</span>
                        <span className="truncate text-aln-text-muted">{asset.name}</span>
                        <Change percentage={asset.change24hPct} className="text-aln-footnote" />
                    </Command.Item>
                ))}
            </Command.List>
        </Command>
    );
};
