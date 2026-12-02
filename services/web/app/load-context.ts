import 'react-router';

declare module 'react-router' {
    interface AppLoadContext {
        /** CSP nonce for this response. Undefined under the Vite dev server. */
        nonce?: string;
    }
}
