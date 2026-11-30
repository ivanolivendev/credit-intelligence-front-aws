# Frontend Harness — instruções específicas
Este arquivo governa a pasta do harness. Para implementar o frontend, o agente deve ler explicitamente
EXECUTAR.md e aplicar suas regras em conjunto com AGENTS.md do repositório de destino.

- V2, commit backend 9db815d: única fonte de rotas e DTOs REST; documentos V2 explicam transições.
- Não usar POST /proposals legado. GET /proposals continua válido.
- A autenticação é Hosted UI Authorization Code + PKCE S256, access token; backend decide acesso.
- Fonte de verdade: Java. Extração, explicação, cálculo e decisão são estados diferentes.
- Não inventar score, risco, cliente, histórico, endpoint ou permissões adicionais.
- Nenhuma decisão automática; nenhuma chamada direta ao Consult Center ou Python.
- Não armazenar nem publicar informação pessoal, JWT, senha, presigned URL, PDF ou detalhes brutos.
- Só fixture sintética e mock claramente separado. Não declarar AWS validado por teste simulado.
- Skill visual: Angular, grafite, Inter/Manrope, Lucide, violeta IA, ciano dados. Respeitar stack existente.
- Preserve arquivos do usuário, gates e CI. Não instalar dependências supérfluas; sem alteração AWS.
- Evidencie cada tarefa: teste, correção, resultado. Não usar `skip`, tolerância ou falso positivo para verde.

## V2 — cloud e release
- Leia cloud/DEPLOYMENT.md e CLOUD_MATRIX.md, além de EXECUTAR.md.
- Escopo cloud: bucket estático separado + CloudFront/OAC + role release OIDC, Terraform separado;
  integração backend só allowlists Cognito/API/S3, via fonte de verdade e autorização explícita.
- Infra/CI primeiro preparar/validar offline. Nenhum apply, push, consumo ou publicação
  sem autorização de escopo/conta/custo adequada. Nenhuma alteração de regra de negócio.
- Após bootstrap autorizado, CI/CD main automatizada; não pedir cada etapa.
- Diferencie local, estático publicado, OAuth/browser, jornada funcional AWS e rollback real.
