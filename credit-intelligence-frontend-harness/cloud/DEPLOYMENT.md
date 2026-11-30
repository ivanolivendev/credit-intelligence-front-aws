# Deployment harness — execução ponta a ponta (J10–J16)

Complemento V2 do harness local. Execute após J00–J09; atividades de infraestrutura
offline podem acontecer em paralelo. Não confunda pacote com infraestrutura implantada.
Sem recursos externos/autorização, finalize trabalho local e reporte o bloqueio exato.
Objetivo: demo AWS com CI/CD automática após bootstrap autorizado, não plataforma bancária.

## J10 — Descoberta, fronteiras e custo
- Investigue repositório frontend, se monorepo ou separado, repo/branch real, workflows, Node,
  Angular builder, AWS CLI/Terraform, backend Terraform, região e conta (us-east-2
  documentada, STS confirma conta); não procurar senha/token em arquivos pessoais.
- Confirme ambiente de demo. Não presuma produção nem use bucket de documentos,
  role ou estado do backend, ou dados reais. Não crie IdP OIDC duplicado.
- Verifique acesso, autorização explícita para criar recursos/alterar allowlists,
  custo máximo e publicar URL pública, em uma única confirmação de escopo, não passo a passo.
  Flag --authorized representa autorização efetiva; não a fabrica.
- Estime custo com configuração real e calculadora/tabela atual AWS (S3 bytes/requests,
  CloudFront requests/transfer/functions/invalidations/retenção/logs opcionais).
  PriceClass_100 é hipótese conservadora, mas Brasil pode ter latência maior; verificar
  PriceClass_200/All conforme público e orçamento. Não alegar grátis. Sugira alerta de budget
  reutilizando existente; budget não é limite rígido de cobrança.
- Baseline: confirme health e contrato V2; callbacks existentes e app client public/code/PKCE,
  fonte de verdade API CORS (Gateway HTTP/REST ou Java), bucket de upload e origens S3 reais.
  Consultas read-only autorizadas, sem imprimir configurações completas.
- Se conta/repo backend/custo desconhecidos, não apply. Faça Terraform local, templates,
  plano de integração, documentação, testes offline; não peça ações intermediárias.

## J11 — Build estático reprodutível
- SPA estática (sem SSR/node runtime, banco ou Fargate novo). Preserve stack existente,
  Angular no vazio. Port 4200 local se coerente com allowlist.
- Configure API/issuer/client ID/Hosted UI/redirect/logout publicamente por ambiente.
  Mock isolado em teste/dev; build release falha se config incompleta, localhost,
  modo mock, endpoint inventado ou callback incorreto. Sem fallback produtivo.
- Angular compatível: production, base href /, output-hashing all, deploy-url
  /releases/<commit-sha>/; confirme CLI instalada. Asset resolver (prefixo release)
  para recursos TS/HTML/CSS (fontes locais, favicon, imagens, public assets).
  Nada de asset absoluto sem prefixo ou relativo ao base /. Para outro builder,
  siga mesmo contrato. Sem SSR/service worker/sourcemaps públicos ou script/event
  handler inline. Desabilite inline critical CSS se inserir script/event handler.
- Copie só resultado browser (não server/package/credenciais) para .ci-release/browser;
  script reprodutível, ignore outputs. Git SHA imutável; config diferente requer novo release.
- Teste artefato final em servidor local que sirva index root e /releases/<sha>/ com
  regras SPA de spa.js; adapte Playwright. Intercepte requests no teste, sem mocks no bundle.
  Teste lazy chunks, deep link, assets, fontes, CSP real, callback fictício sem logs.
- release.py plan verifica caminhos/sha/asset inicial/cache budget/secret markers.
  Não substitui scan completo dependências/PII/segredos, CSP/runtime ou qualidade.

## J12 — Infraestrutura isolada
- Template terraform/modules/frontend + example. Adapte versão do provider à stack,
  lockfile. Validar fmt -check, init -backend=false, validate, policy scan, teste spa.js
  e plano guardado autenticado se autorizado. Não declarar validado sem Terraform.
- Estado remoto segregado (bucket/key existente criptografado, versionado e lock
  compatível com versão Terraform, mecanismo existente); não criar backend state no
  mesmo plano. Não versionar .tfstate, plan binário/JSON; revisar em ambiente privado.
  Não misturar estado backend; importar recursos só com autorização e ownership.
- Bucket estático privado dedicado, OAC SigV4, bucket policy limita GetObject pela
  distribuição e prefixo site/, SSE-S3, ownership enforced, bloqueio público 4 flags,
  versioning, prevent_destroy. Sem site endpoint público. Nunca incluir bucket PDF.
- CloudFront default HTTPS, redirect HTTP, GET/HEAD, roteamento SPA estrito (adapte
  paths reais; missing assets não mascarados), cache min/default 0 para index e
  immutable para /releases/<SHA>, sem query/cookie/origin auth. Não proxy API.
  Sem raw logs callback (code/state). CSP, HSTS, nosniff, no-referrer, frame-ancestors;
  API/Cognito/S3 origens exatas. Style unsafe-inline é exceção limitada para Angular;
  reduzir se viável. Nunca unsafe-inline/eval em script. Fontes locais.
- OIDC GitHub: provider existente, role só release, trust aud sts.amazonaws.com e sub EXATO
  do repo/ref ou environment protegido. GitHub pode usar subject imutável com IDs:
  confirme formato, não registre JWT, sem wildcard. Template pipeline usa environment
  frontend-demo; trust correspondente ao environment, branch main protegida no environment.
  Role sem DeleteObject, IAM admin, Terraform, backend, Cognito ou PDF.
- Exemplo: terraform plan -out=frontend.tfplan; terraform show -json frontend.tfplan
  > plan.private.json; python .../cloud/tools/guard_plan.py plan.private.json --bucket <bucket-exato>.
  Bloqueia delete/replace, tipos e endereços alheios e alguns enfraquecimentos. Não substitui
  revisão completa IAM/plan/custo/ownership. Registre ações/hash sanitizados.
- Só com escopo aprovado aplicar EXATAMENTE binário guardado (não novo plan implícito);
  verifique drift/outputs. Não force unlock, destroy ou state rm. Aguarde CF Deployed e estabilidade do versionamento S3 antes de publicar.

## J13 — Integração em duas fases
1. Após gerar URL HTTPS CloudFront, descubra callback e logout exatos, por exemplo
   https://<cloudfront-domain>/auth/callback e /login; não presumir paths. Alinhar SPA,
   Hosted UI, config release e URI exata Cognito. Preserve localhost e apps,
   code/scopes. Não criar client sem checar validação Java de audience/client_id.
2. No backend Terraform/fonte de verdade (não neste módulo), acrescentar SOMENTE origem
   HTTPS exata no CORS da API e bucket PDF. API: methods/headers necessários
   GET/POST/OPTIONS, Authorization, Content-Type, X-Correlation-Id; expor só headers
   usados. S3: PUT, Content-Type/headers assinatura; sem wildcard origem.
   OPTIONS não depende de JWT/redirect; evitar duplicar CORS Gateway/Spring.
3. Preserve origens/redirects antigos. Plano do dono backend apenas URLs, sem
   substituir client/pool/gateway/bucket/role/DB/ECS/secret ou regra auth; verificar
   nenhuma destruição. Se backend repo inacessível, gerar patch proposto após inspeção
   possível e marcar BLOCKED. Não alterar console/CLI em drift.
4. Apply somente autorizado incluindo mudanças allowlist backend. Verificar Cognito
   callback/logout seguro, OPTIONS API/S3 positivo e origem não permitida negativa.
   Não registrar CPF, PDF, token, presigned URL, dump/HAR/screenshots reais.
   O agente pode gerar arquivo local JSON com site_origin, api_origin, upload_origin
   (só origens HTTPS, sem paths/token/assinatura). Execute:
   python .../cloud/tools/preflight_integration.py --config origins.local.json --authorized-read
   Probe somente OPTIONS; exige headers explicitamente permitidos. Adapte ao endpoint
   upload real se path-style ou headers assinados adicionais, sem imprimir URL temporária.
5. Build real com config final e CSP confirmadas, novo commit para config diferente.
   Não habilitar auto-deploy até pré-requisitos cumpridos.

## J14 — CI/CD e supply chain
- Exemplos .yml.example em workflows, não ativos. Adapte comandos reais; pin ações
  full SHA VERIFICADO no repo oficial, sem inventar refs. .nvmrc/lockfile, scripts
  ci:quality/build; valide actionlint/YAML/workflow schema e dry-run.
- PR gate sem AWS ou workflows privilegiados com código não confiável; sem
  pull_request_target. Main protegida via PR, permissões mínimas; qualidade sem OIDC,
  deploy só job protegido após gates. Mesmo SHA/artefato, sem rebuild; validar no publish.
- Variáveis públicas GitHub CI_PUBLIC_CONFIG_JSON, CI_RELEASE_TARGET_JSON (output Terraform),
  CI_RELEASE_ROLE_ARN, CI_AWS_REGION, CI_AWS_ACCOUNT_ID, CI_DEPLOY_ENABLED (false/ausente
  até bootstrap); environment frontend-demo exclusivo/main. Não senha, API token,
  keys, JWT. Role release separado do role infra; sem Terraform na app pipeline.
- Template npm/.nvmrc, adapte pnpm/yarn. Frozen lockfile, gates/testes/scan/evidência,
  browser test do artefato. Concurrency compartilhada com rollback, cancel-in-progress false.
- Primeiro publish autorizado com automação validada. Após bootstrap único autorizado,
  merge main verde dispara deploy sem apertar botões; falha gate nunca publica.

## J15 — Publicação, smoke e rollback
- release.py Python 3.9+ e AWS CLI v2 com flags condicional/checksum suportadas.
  Preflight target account/region/bucket versionado privado/CF Deployed/OAC/origem.
  --authorized só se autorizado. Layout:
  - site/releases/<git-sha>/*: artefatos imutáveis (inclui index release).
  - manifests/<git-sha>.json: manifesto privado/hash por arquivo.
  - site/index.html: índice ativo referencia prefixo release.
- OAC só lê site/. Sem sync --delete. Upload If-None-Match; se existe validar bytes,
  cache/MIME ou falhar colisão. Verificar bytes antes de índice. Root usa If-Match
  ou If-None-Match. Pipeline serial + precondições. CF invalida /* (uma solicitação
  de caminho wildcard por release, avalie custo); index no-store, assets immutable.
- Comandos (agente substitui SHA/path/target):
  python .../cloud/tools/release.py plan --build-dir .ci-release/browser --release-id <SHA>
  python .../cloud/tools/release.py publish --authorized --target release-target.json --build-dir .ci-release/browser --release-id <SHA>
  python .../cloud/tools/release.py smoke --target release-target.json --release-id <SHA>
  python .../cloud/tools/release.py rollback --authorized --target release-target.json --release-id <PREVIOUS_SHA>
- Smoke HTTP: HTTPS root/login/callback/propostas, HTML hash exato, headers/cache,
  JS versionado, missing asset 403/404, S3 anônimo negado. Não prova JS/OAuth/CORS.
- Falha smoke/invalidation depois de ativar restaura índice anterior por ETag,
  invalida e testa; exit !=0 mesmo com rollback bom. Primeira release sem anterior:
  falha explícita, nenhum delete. Timeout PUT resultado desconhecido: não retry cego,
  verificar root/manifest/ETag antes de rollback. Rollback falho requer diagnóstico.
- Teste rollback em ambiente autorizado com duas releases sintéticas e restauração.
  Sem AWS, autotestes simulam rollback, não comprovam. Retenção conservadora sem
  delete automático inicialmente; medir bytes/versions/custo; manter ativa + anteriores
  necessárias ao rollback/sessões. Política de retenção explícita e autorizada.

## J16 — Aceite integrado e operação
- Browser REAL HTTPS: app carrega, console sem erros, deep link, CSP, rede,
  Hosted UI Auth Code + PKCE, expiração/logout, analyst/admin, CORS API/S3.
  Não registrar code/state/JWT/credenciais; sem automação de credencial de fonte insegura.
- Só autorizado para chamadas que criam registros/custo: PDF sintético do backend
  (não entregue), upload→submit→poll→review→birô→analyze→Bedrock→decisão HUMANA
  explícita→archive admin se autorizado. Agente nunca decide crédito real. Falha
  externa: marcar BLOCKED/NOT_RUN. Não fazer chamadas extras pagas. CI usa mocks.
- README arquitetura/config/URL/SHA/runbook: rollback, troubleshooting 401/403/CORS/
  PKCE/cache/CSP/CDN/Bedrock. Métricas CloudFront Requests/4xx/5xx e custo;
  consultar existentes, budget opcional autorizado. Sem logs brutos/analytics PII;
  correlation UUID aleatório.
- Evidências em docs/frontend-quality/cloud/: infra, allowlists, CI/CD, rollback,
  publicação, browser e custos/lacunas. Sem plan/state completos; IDs sanitizados,
  commit ativo e URL pública. Inclua cloud-matrix.json conforme CLOUD_MATRIX.md.
- Execute cloud_status.py após local accept; declare estado comprovado, não só
  deploy configurado. Script verifica evidências, não prova a realidade.
