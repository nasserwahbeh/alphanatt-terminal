import type { Route } from './+types/not-found';

export { RouteError as ErrorBoundary } from '~/components/route-error';

export const meta: Route.MetaFunction = () => [{ title: 'Page not found · AlphaNatt' }];

export const loader = () => {
    // React Router renders a thrown Response through the nearest ErrorBoundary.
    // eslint-disable-next-line @typescript-eslint/only-throw-error
    throw new Response(null, { status: 404 });
};

export default function NotFoundRoute() {
    return null;
}
