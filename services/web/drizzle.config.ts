import { defineConfig } from 'drizzle-kit';

export default defineConfig({
    dialect: 'postgresql',
    schema: './database/schema.ts',
    out: './drizzle',
    schemaFilter: ['auth'],
    migrations: { table: 'auth_migrations' },
});
