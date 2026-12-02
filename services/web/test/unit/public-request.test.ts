import { describe, expect, it } from 'vitest';
import { restorePublicProtocol } from '../../server/public-request';

const submitForm = (headers: Record<string, string>) =>
    new Request('http://www.alphanatt.com/sign-in?next=/account', {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded', ...headers },
        body: 'email=ada%40example.com',
    });

describe('restorePublicProtocol', () => {
    it('matches the origin the browser sent when TLS ends at the platform', async () => {
        const request = restorePublicProtocol(submitForm({ 'x-forwarded-proto': 'https' }));

        expect(request.url).toBe('https://www.alphanatt.com/sign-in?next=/account');
        expect(request.method).toBe('POST');
        expect((await request.formData()).get('email')).toBe('ada@example.com');
    });

    it('leaves a direct request alone', () => {
        const request = submitForm({});

        expect(restorePublicProtocol(request)).toBe(request);
    });

    it('ignores a protocol it does not know', () => {
        const request = submitForm({ 'x-forwarded-proto': 'ftp' });

        expect(restorePublicProtocol(request)).toBe(request);
    });
});
