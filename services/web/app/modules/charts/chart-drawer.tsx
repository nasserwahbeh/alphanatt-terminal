import { ChevronsUpDown, LayoutGrid } from 'lucide-react';
import { NavLink, useLocation } from 'react-router';
import { Drawer } from 'vaul';
import { cn } from '~/cn';
import { Button } from '~/components/button';
import { CHART_GROUPS, CHARTS } from './catalog';

const LINK_CLASSES =
    'grid h-11 grid-cols-[auto_1fr] items-center gap-3 rounded-aln-control px-3 text-aln-reading text-aln-text-secondary active:bg-aln-pressed [&_svg]:size-4';

/** Chart switcher for narrow screens: a bar naming the open chart, opening a sheet. */
export const ChartDrawer = () => {
    const { pathname, key } = useLocation();
    const current = CHARTS.find((chart) => pathname.startsWith(chart.path));

    return (
        <div className="aln-material sticky top-12 z-(--z-aln-sticky) border-b border-aln-line p-2 lg:hidden">
            <Drawer.Root key={key}>
                <Drawer.Trigger asChild>
                    <Button variant="ghost" className="w-full justify-between bg-aln-hover">
                        {current?.title ?? 'All charts'}
                        <ChevronsUpDown className="text-aln-text-muted" aria-hidden />
                    </Button>
                </Drawer.Trigger>
                <Drawer.Portal>
                    <Drawer.Overlay className="fixed inset-0 z-(--z-aln-modal) bg-aln-scrim" />
                    <Drawer.Content
                        aria-describedby={undefined}
                        className="fixed inset-x-0 bottom-0 z-(--z-aln-modal) grid max-h-[85dvh] grid-rows-[auto_1fr] gap-4 rounded-t-aln-sheet border-t border-aln-line bg-aln-raised pt-4"
                    >
                        <Drawer.Handle className="bg-aln-outline" />
                        <Drawer.Title className="sr-only">Charts</Drawer.Title>
                        <nav
                            aria-label="Charts"
                            className="grid min-h-0 content-start gap-4 overflow-y-auto px-4 pb-8"
                        >
                            <NavLink to="/charts" end className={LINK_CLASSES}>
                                <LayoutGrid aria-hidden />
                                All charts
                            </NavLink>
                            {CHART_GROUPS.map((group) => (
                                <div key={group} className="grid">
                                    <h2 className="px-3 py-1 text-aln-footnote text-aln-text-muted">
                                        {group}
                                    </h2>
                                    {CHARTS.filter((chart) => chart.group === group).map(
                                        (chart) => (
                                            <NavLink
                                                key={chart.path}
                                                to={chart.path}
                                                className={({ isActive }) =>
                                                    cn(
                                                        LINK_CLASSES,
                                                        isActive && 'bg-aln-hover text-aln-text',
                                                    )
                                                }
                                            >
                                                <chart.Icon aria-hidden />
                                                {chart.title}
                                            </NavLink>
                                        ),
                                    )}
                                </div>
                            ))}
                        </nav>
                    </Drawer.Content>
                </Drawer.Portal>
            </Drawer.Root>
        </div>
    );
};
