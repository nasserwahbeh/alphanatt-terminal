import type { ProviderId } from './credentials';

export const PROVIDER_NAMES: Record<ProviderId, string> = {
    google: 'Google',
    github: 'GitHub',
};

export const PROVIDER_LOGOS: Record<ProviderId, string> = {
    google: '/brands/google.svg',
    github: '/brands/github.svg',
};
