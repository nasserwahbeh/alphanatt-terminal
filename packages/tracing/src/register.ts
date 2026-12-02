import { register } from 'node:module';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { HttpInstrumentation } from '@opentelemetry/instrumentation-http';
import { UndiciInstrumentation } from '@opentelemetry/instrumentation-undici';
import { NodeSDK } from '@opentelemetry/sdk-node';

const INSTRUMENTED_MODULES = ['http', 'https', 'node:http', 'node:https'];

// Loaded with `node --import` so modules are patched before the service imports them.
if (process.env['OTEL_EXPORTER_OTLP_ENDPOINT']) {
    // Without this hook only `require` is patched, and the services are ES modules.
    register('@opentelemetry/instrumentation/hook.mjs', import.meta.url, {
        // eslint-disable-next-line id-denylist -- field name fixed by node:module
        data: { include: INSTRUMENTED_MODULES },
    });

    const sdk = new NodeSDK({
        traceExporter: new OTLPTraceExporter(),
        instrumentations: [new HttpInstrumentation(), new UndiciInstrumentation()],
    });

    sdk.start();
}
