import { Outlet, redirect } from 'react-router';
import { Logo } from '~/components/logo';
import { getNextPath } from '~/modules/account/next-path';
import { readSession } from '~/server/auth';
import type { Route } from './+types/layout';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const loader = async ({ request }: Route.LoaderArgs) => {
    const { session, headers } = await readSession(request);

    if (session) {
        return redirect(getNextPath(request.url, '/'), { headers });
    }

    return null;
};

export default function AuthLayoutRoute() {
    return (
        <div className="grid min-h-dvh grid-rows-[auto_1fr]">
            <header className="flex h-12 items-center px-4">
                <Logo />
            </header>
            <main className="mx-auto grid w-full max-w-sm content-start gap-6 px-4 pt-12 pb-16 sm:pt-24">
                <Outlet />
            </main>
        </div>
    );
}
