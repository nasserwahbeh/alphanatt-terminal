import { CHARTS } from '~/modules/charts/catalog';
import { environment } from '~/server/environment';

const STATIC_PATHS = ['/', '/charts', '/indicators', '/indicators/dca'];

export const loader = () => {
    const paths = [...STATIC_PATHS, ...CHARTS.map((chart) => chart.path)];
    const entries = paths
        .map((path) => `<url><loc>${new URL(path, environment.publicUrl).href}</loc></url>`)
        .join('');

    return new Response(
        `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${entries}</urlset>`,
        { headers: { 'Content-Type': 'application/xml; charset=utf-8' } },
    );
};
