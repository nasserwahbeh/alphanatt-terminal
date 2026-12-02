const COMMIT = process.env['GIT_SHA'] ?? process.env['RAILWAY_GIT_COMMIT_SHA'] ?? 'unknown';
const STARTED_AT = new Date().toISOString();

export const loader = () => Response.json({ commit: COMMIT, startedAt: STARTED_AT });
