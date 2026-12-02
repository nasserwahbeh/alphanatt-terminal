import { AxeBuilder } from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

const SCREENS = [
    '/',
    '/charts',
    '/charts/price/BTC',
    '/charts/liquidation',
    '/charts/iv-heatmap',
    '/charts/gex-heatmap',
    '/charts/seasonality',
    '/charts/market-regime',
    '/charts/crypto-breadth',
    '/charts/vwap-momentum',
    '/charts/vams',
    '/charts/power-law',
    '/charts/power-law?axis=log',
    '/indicators',
    '/indicators/dca',
    '/sign-in',
    '/sign-up',
    '/privacy-policy',
    '/terms-of-service',
];

const BLOCKING_IMPACTS = new Set(['serious', 'critical']);

for (const path of SCREENS) {
    test(`${path} renders cleanly`, async ({ page }) => {
        const problems: string[] = [];

        // Chromium reports a blocked script, style or request as a console error.
        page.on('console', (message) => {
            if (message.type() === 'error') {
                problems.push(message.text());
            }
        });
        page.on('pageerror', (error) => {
            problems.push(error.message);
        });

        const response = await page.goto(path, { waitUntil: 'networkidle' });

        expect(response?.status()).toBe(200);
        await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1);

        const { violations } = await new AxeBuilder({ page }).analyze();
        const barriers = violations
            .filter(({ impact }) => BLOCKING_IMPACTS.has(impact ?? ''))
            .map(({ id, nodes }) => `${id}: ${nodes.map((node) => node.html).join(', ')}`);

        expect(barriers).toEqual([]);

        const viewportWidth = page.viewportSize()?.width ?? 0;
        const contentWidth = await page
            .locator('html')
            .evaluate((element: { scrollWidth: number }) => element.scrollWidth);

        expect(contentWidth).toBeLessThanOrEqual(viewportWidth);
        expect(problems).toEqual([]);
    });
}

test('an unknown address keeps the navigation', async ({ page }) => {
    const response = await page.goto('/no-such-page');

    expect(response?.status()).toBe(404);
    await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Search' })).toBeVisible();
});

test('a chart can be read from the keyboard', async ({ page }) => {
    await page.goto('/charts/vams', { waitUntil: 'networkidle' });

    const chart = page.getByRole('slider', { name: /coloured by momentum signal/ });
    const latest = await chart.getAttribute('aria-valuetext');

    await chart.focus();
    await page.keyboard.press('ArrowLeft');
    await expect(chart).not.toHaveAttribute('aria-valuetext', latest ?? '');

    await page.keyboard.press('Escape');
    await expect(chart).toHaveAttribute('aria-valuetext', latest ?? '');
});

test('the asset table drops columns before it runs out of room', async ({ page }) => {
    await page.goto('/');

    for (const width of [320, 390, 580, 710, 800, 930, 1060, 1190, 1320, 1600]) {
        await page.setViewportSize({ width, height: 900 });

        const panel = await page.getByRole('region', { name: 'Assets' }).boundingBox();
        const table = await page.getByRole('table').boundingBox();

        expect(table?.width, `at ${width}px`).toBeLessThanOrEqual(panel?.width ?? 0);
    }
});

test('overlays and ranges change in place', async ({ page }) => {
    await page.goto('/charts/price/BTC', { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: 'MA 50' }).click();
    await expect(page.getByText('MA 50')).toHaveCount(1);
    await page.getByRole('button', { name: 'MA 50' }).click();
    await expect(page.getByText('MA 50')).toHaveCount(2);

    await page.goto('/charts/liquidation', { waitUntil: 'networkidle' });
    await page.getByRole('radio', { name: '1M' }).click();
    await expect(page).toHaveURL('/charts/liquidation?range=1m');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Liquidation map');
    await expect(page.getByRole('slider', { name: /liquidation density/ })).toBeVisible();
});

test('another asset can be chosen without leaving the chart', async ({ page }) => {
    await page.goto('/charts/seasonality', { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: 'Asset: BTC' }).click();
    await page.getByRole('combobox', { name: 'Find an asset' }).fill('eth');
    await expect(page.getByRole('option', { name: /^ETH/ }).first()).toBeVisible();
    await page.keyboard.press('Enter');

    await expect(page.getByRole('button', { name: 'Asset: ETH' })).toBeFocused();
    await expect(page).toHaveURL('/charts/seasonality?symbol=ETH');
});

test('search opens from the keyboard and jumps to a chart', async ({ page }) => {
    await page.goto('/', { waitUntil: 'networkidle' });
    await page.keyboard.press('Control+k');
    await page.getByRole('combobox', { name: 'Search' }).fill('seas');
    await page.keyboard.press('Enter');

    await expect(page.getByRole('heading', { level: 1, name: 'Seasonality' })).toBeVisible();
});
