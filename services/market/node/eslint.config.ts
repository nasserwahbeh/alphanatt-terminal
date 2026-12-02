import { base } from '@alphanatt/eslint';

export default [
    ...base,
    {
        // Venue payloads are parsed under the field names the venues publish, such as `data`.
        files: ['src/venues/**'],
        rules: { 'id-denylist': 'off' },
    },
];
