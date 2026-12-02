import { defineConfig } from 'tsup';

export default defineConfig({
    entry: ['src/api.ts', 'src/worker.ts', 'src/migrate.ts'],
    format: 'esm',
    target: 'node24',
    sourcemap: true,
    clean: true,
    env: { BUILD_TIME: new Date().toISOString() },
});
