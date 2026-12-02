import { OpenAPIHono } from '@hono/zod-openapi';
import * as routes from './routes.ts';

export const DOCUMENT_CONFIG = {
    openapi: '3.1.0',
    // eslint-disable-next-line id-denylist -- field name fixed by the OpenAPI specification
    info: {
        title: 'AlphaNatt market API',
        version: '1.0.0',
        description: 'Crypto market structure, derivatives and quantitative models.',
        license: { name: 'MIT', identifier: 'MIT' },
    },
};

/** OpenAPI 3.1 document for every public route, built without starting the service. */
export const buildOpenApiDocument = () => {
    const registry = new OpenAPIHono();

    for (const route of Object.values(routes)) {
        registry.openAPIRegistry.registerPath(route);
    }

    return registry.getOpenAPI31Document(DOCUMENT_CONFIG);
};
