import { writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { buildOpenApiDocument } from '~/contract/document.ts';

const OUTPUT_PATH = resolve(import.meta.dirname, '../../sdk/openapi.json');

await writeFile(OUTPUT_PATH, `${JSON.stringify(buildOpenApiDocument(), null, 4)}\n`);

console.log(`Wrote ${OUTPUT_PATH}`);
