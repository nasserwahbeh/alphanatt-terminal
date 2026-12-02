import { LayoutGrid, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { NavLink } from 'react-router';
import { cn } from '~/cn';
import { Button } from '~/components/button';
import { CHART_GROUPS, CHARTS } from './catalog';

interface RailLinkProps {
    to: string;
    title: string;
    Icon: LucideIcon;
    isCollapsed: boolean;
    isExact?: boolean;
}

const RailLink = ({ to, title, Icon, isCollapsed, isExact = false }: RailLinkProps) => (
    <NavLink
        to={to}
        end={isExact}
        prefetch="intent"
        title={isCollapsed ? title : undefined}
        className={({ isActive }) =>
            cn(
                'grid h-8 grid-cols-[auto_1fr] items-center gap-3 rounded-aln-control px-2 text-aln-text-secondary -outline-offset-2 transition-colors duration-100 hover:bg-aln-hover hover:text-aln-text active:bg-aln-pressed [&_svg]:size-4 [&_svg]:text-aln-text-muted',
                isCollapsed && 'size-8 grid-cols-1 justify-items-center',
                isActive && 'bg-aln-hover font-medium text-aln-text [&_svg]:text-aln-text',
            )
        }
    >
        <Icon aria-hidden />
        <span className={isCollapsed ? 'sr-only' : 'truncate'}>{title}</span>
    </NavLink>
);

interface ChartRailProps {
    isCollapsed: boolean;
    onToggle: () => void;
}

/** Leading navigation between charts on wide screens. */
export const ChartRail = ({ isCollapsed, onToggle }: ChartRailProps) => (
    <div
        className={cn(
            'sticky top-12 hidden h-[calc(100dvh---spacing(12))] grid-rows-[1fr_auto] border-e border-aln-line lg:grid',
            isCollapsed ? 'w-12' : 'w-64',
        )}
    >
        <nav
            aria-label="Charts"
            className="grid min-h-0 [scrollbar-width:none] content-start gap-4 overflow-y-auto p-2"
        >
            <RailLink
                to="/charts"
                title="All charts"
                Icon={LayoutGrid}
                isCollapsed={isCollapsed}
                isExact
            />
            {CHART_GROUPS.map((group) => (
                <div key={group} className="grid gap-px">
                    {!isCollapsed && (
                        <h2 className="px-2 py-1 text-aln-footnote text-aln-text-muted">{group}</h2>
                    )}
                    {CHARTS.filter((chart) => chart.group === group).map((chart) => (
                        <RailLink
                            key={chart.path}
                            to={chart.path}
                            title={chart.title}
                            Icon={chart.Icon}
                            isCollapsed={isCollapsed}
                        />
                    ))}
                </div>
            ))}
        </nav>
        <div className="border-t border-aln-line p-2">
            <Button
                variant="ghost"
                size="icon"
                aria-label={isCollapsed ? 'Expand chart list' : 'Collapse chart list'}
                aria-expanded={!isCollapsed}
                onClick={onToggle}
            >
                {isCollapsed ? <PanelLeftOpen aria-hidden /> : <PanelLeftClose aria-hidden />}
            </Button>
        </div>
    </div>
);
