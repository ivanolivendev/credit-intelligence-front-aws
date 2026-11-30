# Entrega
Execute `npm ci`, `npm run start`, ou os scripts de gate em `package.json`. Rotas locais: `/proposals`, `/new` e `/auth/callback`. Configure somente valores públicos de API/Hosted UI por ambiente e mantenha mock fora de release. O frontend não altera backend, AWS ou regra financeira; cálculos e decisões permanecem autoritativos no servidor.
