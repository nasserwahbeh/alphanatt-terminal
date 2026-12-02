import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import EmbeddedPostgres from 'embedded-postgres';

const PORT = 55432;
const DATABASES = ['alphanatt', 'alphanatt_test'];
const DATA_DIRECTORY = resolve(import.meta.dirname, '../.postgres');

const server = new EmbeddedPostgres({
    databaseDir: DATA_DIRECTORY,
    user: 'alphanatt',
    password: 'alphanatt',
    port: PORT,
    persistent: true,
    initdbFlags: ['--encoding=UTF8', '--locale=C'],
});

const isInitialised = existsSync(resolve(DATA_DIRECTORY, 'PG_VERSION'));

if (!isInitialised) {
    await server.initialise();
}

await server.start();

if (!isInitialised) {
    for (const database of DATABASES) {
        await server.createDatabase(database);
    }
}

console.log(`Postgres ready on postgres://alphanatt:alphanatt@localhost:${PORT}/alphanatt`);

const stopServer = async () => {
    await server.stop();
    process.exit(0);
};

process.on('SIGINT', () => void stopServer());
process.on('SIGTERM', () => void stopServer());
