import { pgSchema } from 'drizzle-orm/pg-core';

/** Postgres schema owned by the market service. */
export const market = pgSchema('market');
