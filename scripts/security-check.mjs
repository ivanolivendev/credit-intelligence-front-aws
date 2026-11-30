import { readFileSync } from 'node:fs'; import { globSync } from 'node:fs';
const files = globSync('src/**/*.{ts,html,scss}'); const forbidden = [/AKIA[0-9A-Z]{16}/, /USER_PASSWORD_AUTH/, /localStorage\.setItem\([^)]*token/i, /console\.log\([^)]*(token|cpf|password)/i];
for (const file of files) { const text=readFileSync(file,'utf8'); if (forbidden.some((rule)=>rule.test(text))) throw new Error(`Possível segredo ou fluxo inseguro em ${file}`); }
process.stdout.write(`Security static check passed for ${files.length} files.\n`);
