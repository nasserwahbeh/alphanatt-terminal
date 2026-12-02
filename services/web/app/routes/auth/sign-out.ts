import { redirect } from 'react-router';
import { forwardCookies, postToAuth } from '~/server/auth';
import type { Route } from './+types/sign-out';

export const loader = () => redirect('/');

export const action = async ({ request }: Route.ActionArgs) => {
    const response = await postToAuth(request, '/sign-out', {});

    return redirect('/', { headers: forwardCookies(response) });
};
