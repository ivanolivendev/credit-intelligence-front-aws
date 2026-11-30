import eslint from '@eslint/js';
import tseslint from 'typescript-eslint';
export default tseslint.config(eslint.configs.recommended, ...tseslint.configs.recommended, { ignores: ['dist/**', '.ci-release/**', '.angular/**', 'node_modules/**', 'test-results/**', 'credit-intelligence-frontend-harness/**'] }, { languageOptions:{globals:{process:'readonly'}}, rules: { '@typescript-eslint/no-explicit-any': 'error', '@typescript-eslint/no-non-null-assertion': 'error' } });
