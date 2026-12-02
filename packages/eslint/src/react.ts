import type { Linter } from 'eslint';
import jsxA11y from 'eslint-plugin-jsx-a11y';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';
import { base } from './index.ts';

/** `base` plus the hooks and accessibility rules for React applications. */
export const react: Linter.Config[] = [
    ...base,
    jsxA11y.flatConfigs.strict,
    reactHooks.configs.flat.recommended,
    {
        files: ['app/**/*.{ts,tsx}'],
        languageOptions: { globals: globals.browser },
    },
];
