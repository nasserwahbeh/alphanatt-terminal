import { defineConfig } from 'vitest/config';

export default defineConfig({
    resolve: { tsconfigPaths: true },
    test: { include: ['app/**/*.test.ts', 'test/unit/**/*.test.ts'] },
});
