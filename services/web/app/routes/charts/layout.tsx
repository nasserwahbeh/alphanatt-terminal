import { useState } from 'react';
import { Outlet } from 'react-router';
import { ChartDrawer } from '~/modules/charts/chart-drawer';
import { ChartRail } from '~/modules/charts/chart-rail';
import { isRailCollapsed, rememberRail } from '~/modules/charts/rail-preference';
import type { Route } from './+types/layout';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const loader = ({ request }: Route.LoaderArgs) => ({
    isRailCollapsed: isRailCollapsed(request),
});

export const shouldRevalidate = () => false;

export default function ChartsLayoutRoute({ loaderData }: Route.ComponentProps) {
    const [isCollapsed, setIsCollapsed] = useState(loaderData.isRailCollapsed);

    return (
        <div className="grid min-w-0 lg:grid-cols-[auto_1fr]">
            <ChartRail
                isCollapsed={isCollapsed}
                onToggle={() => {
                    setIsCollapsed(!isCollapsed);
                    rememberRail(!isCollapsed);
                }}
            />
            <ChartDrawer />
            <div className="min-w-0">
                <Outlet />
            </div>
        </div>
    );
}
