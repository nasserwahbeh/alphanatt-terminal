import { ArrowUpRight, Search } from 'lucide-react';
import { useDeferredValue, useState } from 'react';
import { useSearchParams } from 'react-router';
import { Button } from '~/components/button';
import { SegmentedControl } from '~/components/segmented-control';
import { StatusMessage } from '~/components/status-message';
import { filterScripts, SCRIPT_IMAGE_WIDTH, SCRIPT_CATEGORIES } from './scripts';
import type { PublishedScript } from './scripts';

const EVERY_CATEGORY = 'All';

const CATEGORY_OPTIONS = [EVERY_CATEGORY, ...SCRIPT_CATEGORIES].map((category) => ({
    value: category,
    label: category,
}));

const ScriptEntry = ({ script }: { script: PublishedScript }) => (
    <li className="relative grid content-start overflow-hidden rounded-aln-panel border border-aln-line bg-aln-surface transition-colors duration-100 hover:bg-aln-raised has-[a:active]:bg-aln-overlay">
        <img
            src={`/indicators/${script.id}.webp`}
            alt={script.imageAlt}
            width={SCRIPT_IMAGE_WIDTH}
            height={script.imageHeight}
            loading="lazy"
            decoding="async"
            className="aspect-[5/2] w-full border-b border-aln-line object-cover object-left"
        />
        <div className="grid gap-2 p-4">
            <div className="flex items-baseline justify-between gap-4">
                <h3 className="text-aln-reading font-medium">
                    <a
                        href={script.url}
                        target="_blank"
                        rel="noreferrer"
                        className="-outline-offset-2 after:absolute after:inset-0 after:rounded-aln-panel focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-aln-focus"
                    >
                        {script.title}
                        <span className="sr-only"> on TradingView, opens in a new tab</span>
                    </a>
                </h3>
                <span className="text-aln-footnote text-aln-text-muted">{script.category}</span>
            </div>
            <p className="text-pretty text-aln-text-secondary">{script.summary}</p>
            <p
                aria-hidden
                className="flex items-center gap-1 text-aln-footnote font-medium text-aln-text"
            >
                Open on TradingView
                <ArrowUpRight className="size-3.5" />
            </p>
        </div>
    </li>
);

/** Published TradingView scripts, filtered by category in the URL and by text. */
export const ScriptLibrary = () => {
    const [searchParams, setSearchParams] = useSearchParams();
    const [searchText, setSearchText] = useState('');
    const deferredText = useDeferredValue(searchText);

    const requestedCategory = searchParams.get('category');
    const category = SCRIPT_CATEGORIES.find((candidate) => candidate === requestedCategory) ?? null;
    const scripts = filterScripts(category, deferredText);

    const selectCategory = (next: string) => {
        setSearchParams(next === EVERY_CATEGORY ? {} : { category: next }, {
            replace: true,
            preventScrollReset: true,
        });
    };

    return (
        <section aria-labelledby="scripts-heading" className="grid gap-4">
            <div className="grid gap-1">
                <h2 id="scripts-heading" className="text-aln-title font-semibold">
                    TradingView scripts
                </h2>
                <p className="text-aln-text-secondary">
                    Open a script to add it to your own chart on any symbol.
                </p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="-mx-4 max-w-screen overflow-x-auto px-4">
                    <SegmentedControl
                        label="Category"
                        value={category ?? EVERY_CATEGORY}
                        options={CATEGORY_OPTIONS}
                        onValueChange={selectCategory}
                        className="min-w-120"
                    />
                </div>
                <label className="relative w-full sm:w-56">
                    <span className="sr-only">Search scripts</span>
                    <Search
                        className="pointer-events-none absolute inset-y-0 start-2 my-auto size-4 text-aln-text-muted"
                        aria-hidden
                    />
                    <input
                        type="search"
                        value={searchText}
                        onChange={(event) => {
                            setSearchText(event.target.value);
                        }}
                        placeholder="Search scripts"
                        className="h-8 w-full rounded-aln-control border border-aln-outline bg-aln-canvas ps-8 pe-2 transition-colors duration-100 placeholder:text-aln-text-muted hover:border-aln-text-secondary pointer-coarse:h-10"
                    />
                </label>
            </div>

            <output className="sr-only">{scripts.length} scripts shown</output>

            {scripts.length === 0 ? (
                <StatusMessage
                    title="No script matches"
                    detail="Try a shorter search, or look through every category."
                >
                    <Button
                        onClick={() => {
                            setSearchText('');
                            selectCategory(EVERY_CATEGORY);
                        }}
                    >
                        Show all scripts
                    </Button>
                </StatusMessage>
            ) : (
                <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                    {scripts.map((script) => (
                        <ScriptEntry key={script.id} script={script} />
                    ))}
                </ul>
            )}
        </section>
    );
};
