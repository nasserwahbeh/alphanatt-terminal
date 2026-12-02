import { createLogger } from '@alphanatt/tracing';
import { environment } from './environment';

export const logger = createLogger({
    service: 'web',
    level: environment.logLevel,
    redact: ['headers.cookie', 'headers.authorization', 'password', 'token'],
});
