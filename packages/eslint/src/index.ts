import eslint from '@eslint/js';
import { defineConfig } from 'eslint/config';
import globals from 'globals';
import tseslint from 'typescript-eslint';

const BANNED_IDENTIFIERS = [
    'data',
    'info',
    'tmp',
    'temp',
    'flag',
    'obj',
    'object',
    'handle',
    'run',
    'manager',
    'helper',
    'utils',
    'btn',
    'usr',
    'pwd',
    'mgr',
    'dto',
    'dao',
];

const SHORT_IDENTIFIERS = [
    'i',
    'j',
    'k',
    '_',
    'x',
    'y',
    'id',
    'db',
    'ip',
    'kv',
    'ws',
    'cn',
    'to',
    'up',
    'eq',
    'gt',
    'lt',
    'or',
];

const IGNORED_PATHS = [
    '**/dist/**',
    '**/generated/**',
    '**/drizzle/**',
    '**/.react-router/**',
    '**/coverage/**',
];

/** Shared flat config for every TypeScript package in the workspace. */
export const base = defineConfig(
    { ignores: IGNORED_PATHS },
    eslint.configs.recommended,
    tseslint.configs.recommendedTypeChecked,
    {
        languageOptions: {
            globals: globals.node,
            parserOptions: { projectService: true },
        },
        linterOptions: { reportUnusedDisableDirectives: 'error' },
        rules: {
            curly: ['error', 'all'],
            eqeqeq: ['error', 'always'],
            'no-console': 'error',
            'id-denylist': ['error', ...BANNED_IDENTIFIERS],
            'id-length': [
                'error',
                {
                    min: 3,
                    exceptions: SHORT_IDENTIFIERS,
                    properties: 'never',
                    exceptionPatterns: ['^[A-Z]$'],
                },
            ],
            'padding-line-between-statements': [
                'error',
                {
                    blankLine: 'always',
                    prev: '*',
                    next: ['return', 'if', 'for', 'while', 'switch', 'try', 'function'],
                },
                {
                    blankLine: 'always',
                    prev: ['if', 'for', 'while', 'switch', 'try', 'function', 'import'],
                    next: '*',
                },
                { blankLine: 'any', prev: 'import', next: 'import' },
            ],
            '@typescript-eslint/consistent-type-imports': 'error',
            '@typescript-eslint/no-floating-promises': 'error',
            '@typescript-eslint/no-misused-promises': [
                'error',
                { checksVoidReturn: { attributes: false } },
            ],
            '@typescript-eslint/no-non-null-assertion': 'error',
            '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
            '@typescript-eslint/naming-convention': [
                'error',
                { selector: 'typeLike', format: ['PascalCase'] },
                { selector: 'function', format: ['camelCase', 'PascalCase'] },
            ],
        },
    },
    {
        files: ['**/scripts/**', '**/*.config.ts'],
        rules: { 'no-console': 'off' },
    },
);
