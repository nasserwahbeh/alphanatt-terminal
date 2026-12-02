import { environment } from '~/server/environment';

export const loader = () =>
    new Response(
        [
            'User-agent: *',
            'Disallow: /account',
            'Disallow: /api/',
            `Sitemap: ${new URL('/sitemap.xml', environment.publicUrl).href}`,
            '',
        ].join('\n'),
        { headers: { 'Content-Type': 'text/plain; charset=utf-8' } },
    );
