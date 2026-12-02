import { randomUUID } from 'node:crypto';
import { AxeBuilder } from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

const PASSWORD = 'correct horse battery';

test('visitors are sent to sign in before the account page', async ({ page }) => {
    await page.goto('/account');

    await expect(page).toHaveURL('/sign-in?next=/account');
});

test('wrong credentials are explained and focused', async ({ page }) => {
    await page.goto('/sign-in', { waitUntil: 'networkidle' });
    await page.getByLabel('Email').fill('nobody@example.com');
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign in' }).click();

    await expect(page.getByRole('alert')).toBeFocused();
    await expect(page.getByRole('alert')).toContainText('do not match');
});

test('an account can be created, used and deleted', async ({ page }) => {
    const email = `${randomUUID()}@example.com`;

    await page.goto('/sign-up?next=/account', { waitUntil: 'networkidle' });
    await page.getByLabel('Name').fill('Ada Lovelace');
    await page.getByLabel('Email').fill(email);
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
    await page.getByRole('button', { name: 'Create account' }).click();

    await expect(page.getByRole('heading', { name: 'Account', exact: true })).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toEqual([]);

    await page.getByLabel('Name').fill('Ada King');
    await page.getByRole('button', { name: 'Save name' }).click();
    await expect(page.getByText('Name saved')).toBeVisible();

    await page.getByRole('button', { name: 'Sign out', exact: true }).click();
    await expect(page).toHaveURL('/');

    await page.goto('/sign-in?next=/account', { waitUntil: 'networkidle' });
    await page.getByLabel('Email').fill(email);
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page.getByLabel('Name')).toHaveValue('Ada King');

    await page.getByRole('button', { name: 'Delete account' }).click();

    const dialog = page.getByRole('alertdialog');

    await dialog.getByLabel('Confirm with your password', { exact: true }).fill('wrong password');
    await dialog.getByRole('button', { name: 'Delete account' }).click();
    await expect(dialog.getByText('That is not your current password')).toBeVisible();

    await dialog.getByLabel('Confirm with your password', { exact: true }).fill(PASSWORD);
    await dialog.getByRole('button', { name: 'Delete account' }).click();
    await expect(page).toHaveURL('/');

    await page.goto('/account');
    await expect(page).toHaveURL('/sign-in?next=/account');
});
