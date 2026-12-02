import createClient from 'openapi-fetch';
import type { Client, ClientOptions } from 'openapi-fetch';
import type { paths } from './generated/schema.ts';

export type MarketClient = Client<paths>;

/** Typed client for the market API, generated from the service's OpenAPI document. */
export const createMarketClient = (options: ClientOptions): MarketClient =>
    createClient<paths>(options);

export type * from './generated/schema.ts';
