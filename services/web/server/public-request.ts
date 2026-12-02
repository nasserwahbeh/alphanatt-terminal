const PUBLIC_PROTOCOLS = new Set(['http', 'https']);

/**
 * The request as the visitor made it. The platform terminates TLS, so the socket sees `http` while
 * the browser's `Origin` says `https`, which React Router rejects as a forged form submission.
 */
export const restorePublicProtocol = (request: Request): Request => {
    const protocol = request.headers.get('x-forwarded-proto');
    const url = new URL(request.url);

    if (protocol === null || !PUBLIC_PROTOCOLS.has(protocol) || url.protocol === `${protocol}:`) {
        return request;
    }

    url.protocol = protocol;

    return new Request(url, {
        method: request.method,
        headers: request.headers,
        body: request.body,
        signal: request.signal,
        duplex: 'half',
    });
};
