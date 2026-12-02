import { createContext, use } from 'react';

const NonceContext = createContext<string | undefined>(undefined);

export const NonceProvider = NonceContext.Provider;

/** Per-response CSP nonce. Defined on the server only, where inline scripts are emitted. */
export const useNonce = (): string | undefined => use(NonceContext);
