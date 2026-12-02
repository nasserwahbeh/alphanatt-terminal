import { isRouteErrorResponse, Link, useRevalidator, useRouteError } from 'react-router';
import { Button } from './button';
import { StatusMessage } from './status-message';

const describeError = (error: unknown) => {
    if (!isRouteErrorResponse(error)) {
        return {
            title: 'This page could not be displayed',
            detail: 'Something failed while rendering it. Trying again usually fixes it.',
        };
    }

    if (error.status === 404) {
        return {
            title: 'Page not found',
            detail: 'The address may be mistyped, or the page was removed from the terminal.',
        };
    }

    if (error.status === 503) {
        return {
            title: 'This reading is not ready',
            detail: 'This series is still syncing, which takes a few minutes, or the asset is too new to have enough history.',
        };
    }

    return {
        title: 'The request failed',
        detail: `The server answered with status ${error.status}.`,
    };
};

/** Boundary every route module exports as `ErrorBoundary`. */
export const RouteError = () => {
    const error = useRouteError();
    const revalidator = useRevalidator();
    const isResponse = isRouteErrorResponse(error);

    const retry = () => {
        // A script that failed to load stays failed until the document is fetched again.
        if (isResponse) {
            void revalidator.revalidate();
        } else {
            window.location.reload();
        }
    };

    return (
        <main className="grid min-h-[60dvh] place-items-center">
            <StatusMessage {...describeError(error)} isPage>
                <div className="flex gap-2">
                    {!(isResponse && error.status === 404) && (
                        <Button
                            variant="primary"
                            isPending={revalidator.state === 'loading'}
                            onClick={retry}
                        >
                            Try again
                        </Button>
                    )}
                    <Button asChild>
                        <Link to="/">Go to markets</Link>
                    </Button>
                </div>
            </StatusMessage>
        </main>
    );
};
