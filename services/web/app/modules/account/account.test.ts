import { describe, expect, it } from 'vitest';
import { AccountForm, SignUpForm } from './credentials';
import { describeDevice } from './describe-device';
import { getFieldErrors } from './field-errors';
import { getNextPath } from './next-path';

const buildSignInUrl = (next: string) =>
    `https://www.alphanatt.com/sign-in?next=${encodeURIComponent(next)}`;

describe('getNextPath', () => {
    it.each(['/account', '/charts/price/BTC?interval=1d', '/indicators#scripts'])(
        'keeps the site path %s',
        (path) => {
            expect(getNextPath(buildSignInUrl(path), '/')).toBe(path);
        },
    );

    it.each([
        'https://evil.example',
        '//evil.example',
        '/\\evil.example',
        '/\t/evil.example',
        '/.//evil.example',
        'javascript:alert(1)',
        'account',
        '',
    ])('rejects %j', (path) => {
        expect(getNextPath(buildSignInUrl(path), '/')).toBe('/');
    });

    it('uses the fallback when nothing was requested', () => {
        expect(getNextPath('https://www.alphanatt.com/sign-in', '/charts')).toBe('/charts');
    });
});

describe('SignUpForm', () => {
    it('normalises the email and name', () => {
        expect(
            SignUpForm.parse({
                name: ' Ada ',
                email: ' Ada@Example.COM ',
                password: 'long-enough',
            }),
        ).toEqual({ name: 'Ada', email: 'ada@example.com', password: 'long-enough' });
    });

    it('reports one message per invalid field', () => {
        const result = SignUpForm.safeParse({ name: '', email: 'ada', password: 'short' });

        expect(result.success).toBe(false);
        expect(result.error && getFieldErrors(result.error)).toEqual({
            name: 'Enter your name',
            email: 'Enter a valid email address',
            password: 'Use at least 8 characters',
        });
    });
});

describe('AccountForm', () => {
    it('rejects an unknown intent', () => {
        expect(AccountForm.safeParse({ intent: 'upgrade' }).success).toBe(false);
    });

    it('allows deletion without a password for provider accounts', () => {
        expect(AccountForm.safeParse({ intent: 'delete' }).success).toBe(true);
    });
});

describe('describeDevice', () => {
    it('names the browser and system', () => {
        expect(
            describeDevice(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36 Edg/140.0',
            ),
        ).toBe('Edge on Windows');
    });

    it('admits when it cannot tell', () => {
        expect(describeDevice(null)).toBe('Unrecognised browser');
    });
});
