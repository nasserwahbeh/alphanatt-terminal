import { defineConfig, devices } from '@playwright/test';

const BASE_URL = process.env['ALN_E2E_URL'] ?? 'http://localhost:3000';

export default defineConfig({
    testDir: './test/e2e',
    fullyParallel: true,
    retries: process.env['CI'] ? 1 : 0,
    reporter: process.env['CI'] ? 'github' : 'list',
    use: { baseURL: BASE_URL, trace: 'retain-on-failure' },
    projects: [
        {
            name: 'desktop',
            use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
        },
        { name: 'mobile', use: { ...devices['Pixel 7'], viewport: { width: 390, height: 844 } } },
    ],
    webServer: {
        command: 'pnpm dev',
        url: `${BASE_URL}/livez`,
        reuseExistingServer: true,
    },
});
