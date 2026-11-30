# Matriz adicional (C01–C16)
Registre todos em docs/frontend-quality/cloud/cloud-matrix.json. Cada chave Cxx:
{"status":"PASS","mode":"offline","paths":["docs/frontend-quality/cloud/infra.md"],"evidence":"resultado real sanitizado"}
Status PASS/FAIL/BLOCKED/NOT_RUN; mode offline/mock/real. Paths existentes dentro do
repo obrigatórios para PASS, justificativa real inclusive bloqueios. Nada inventado.
C12–C16 com PASS real devem incluir release_id com SHA Git completa da versão ativa
demonstrada, idêntica entre eles. Para rollback documente versão anterior testada
e a versão ativa restaurada ao final. Revalide evidências se mudar a release.

| ID | Gate | Modo PASS |
|---|---|---|
| C01 | Inventário stack/ambiente/fronteira/custo | offline/real |
| C02 | Terraform fmt/init -backend=false/validate + policy scan | offline |
| C03 | Roteamento SPA, precondições, rollback simulado e guard plan | offline/mock |
| C04 | Build estático, config release válida, manifesto, sem mock/map/segredo | offline |
| C05 | E2E artefato release-prefix, lazy assets, deep link, CSP/a11y | mock/offline |
| C06 | CI/CD e rollback workflows adaptados/lint, SHA, permissões | offline |
| C07 | Plano allowlists/state/papéis | offline/real |
| C08 | Runbook, custo, privacidade, retenção, segurança | offline/real |
| C09 | Conta/autorização/plano autenticado revisado e aplicado sem destruição | real |
| C10 | CloudFront/S3 OAC real Deployed, HTTPS, privado, headers | real |
| C11 | Cognito + CORS API/S3 configurados/preflight +/- | real |
| C12 | OIDC GitHub auto-deploy main, mesmo artefato, smoke estático | real |
| C13 | Rollback real demo (duas releases e restauração) | real |
| C14 | Browser real: PKCE/auth/401/403/logout/navegação/CORS | real |
| C15 | Jornada sintética real autorizada, decisão explícita humana | real |
| C16 | Operação: URL/SHA ativo, riscos, métricas/roteiro | real |

Estados independentes:
- PREPARACAO_LOCAL: C01–C08 + aceite J00–J09 atual.
- PUBLICACAO_ESTEIRA: C09–C12 e C16 reais; site estático/CI não prova login.
- ROLLBACK_COMPROVADO: C13 real.
- INTEGRACAO_NAVEGADOR: C11/C14 real.
- FUNCIONAL_AWS: C14/C15 real.
- ENTREGA_PONTA_A_PONTA: todos. Falha/ausência impedem aprovação.
