import { eq, sql } from 'drizzle-orm';
import type { z } from 'zod';
import type { MarketDatabase } from '~/database.ts';
import { SeriesNotReadyError } from '~/errors.ts';
import { modelSnapshots } from '~/schema/index.ts';
import type { ModelKey } from '~/schema/index.ts';

export const writeModelSnapshot = async (
    db: MarketDatabase,
    model: ModelKey,
    payload: unknown,
): Promise<void> => {
    await db
        .insert(modelSnapshots)
        .values({ model, payload, computedAt: new Date() })
        .onConflictDoUpdate({
            target: modelSnapshots.model,
            set: { payload: sql`excluded.payload`, computedAt: sql`excluded.computed_at` },
        });
};

export interface ModelSnapshot<Payload> {
    payload: Payload;
    computedAt: Date;
}

/** Latest snapshot, or undefined when none is stored or it predates the current schema. */
export const findModelSnapshot = async <Schema extends z.ZodType>(
    db: MarketDatabase,
    model: ModelKey,
    schema: Schema,
): Promise<ModelSnapshot<z.output<Schema>> | undefined> => {
    const [snapshot] = await db
        .select({ payload: modelSnapshots.payload, computedAt: modelSnapshots.computedAt })
        .from(modelSnapshots)
        .where(eq(modelSnapshots.model, model));

    const parsed = schema.safeParse(snapshot?.payload);

    return snapshot && parsed.success
        ? { payload: parsed.data, computedAt: snapshot.computedAt }
        : undefined;
};

/** Like {@link findModelSnapshot}, but throws {@link SeriesNotReadyError} when it is missing. */
export const readModelSnapshot = async <Schema extends z.ZodType>(
    db: MarketDatabase,
    model: ModelKey,
    schema: Schema,
): Promise<ModelSnapshot<z.output<Schema>>> => {
    const snapshot = await findModelSnapshot(db, model, schema);

    if (!snapshot) {
        throw new SeriesNotReadyError(model);
    }

    return snapshot;
};
