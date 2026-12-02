import { defineConfig } from 'tsup';

export default defineConfig({
    entry: ['server/index.ts', 'server/migrate.ts', 'server/import-legacy-accounts.ts'],
    outDir: 'dist/node',
    format: 'esm',
    target: 'node24',
    clean: true,
});
