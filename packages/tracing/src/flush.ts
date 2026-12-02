import { ProxyTracerProvider, trace } from '@opentelemetry/api';
import type { TracerProvider } from '@opentelemetry/api';

interface FlushableProvider extends TracerProvider {
    forceFlush(): Promise<void>;
}

const isFlushable = (provider: TracerProvider): provider is FlushableProvider =>
    'forceFlush' in provider && typeof provider.forceFlush === 'function';

/** Exports the spans still buffered, so a shutdown does not lose them. */
export const flushTraces = async (): Promise<void> => {
    const provider = trace.getTracerProvider();
    const delegate = provider instanceof ProxyTracerProvider ? provider.getDelegate() : provider;

    if (isFlushable(delegate)) {
        await delegate.forceFlush();
    }
};
