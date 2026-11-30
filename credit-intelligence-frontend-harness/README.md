# Credit Intelligence — Frontend Harness V2
**Backend de referência: 9db815d · Handoff V2 · 30/11/2026**

## Uso: uma instrução ao Codex
Extraia o ZIP na raiz do repositório frontend, mantendo credit-intelligence-frontend-harness/
ao lado do package.json (se existente). Se já usou a V1, substitua apenas o pacote do harness,
preservando .local/ e alterações da aplicação. Não sobrescreva fontes e AGENTS da raiz.
Abra o Codex no repo e envie:

> Execute integralmente credit-intelligence-frontend-harness/EXECUTAR.md. Trabalhe
> autonomamente até concluir a aplicação, os gates, Terraform, CI/CD, integração e
> publicação AWS dentro do escopo autorizado. Resolva problemas sem aprovações
> intermediárias; se faltar permissão/orçamento/acesso material, prepare tudo offline
> e informe uma única pendência objetiva. Não altere regras de crédito nem destrua recursos.

O pacote não contém a aplicação frontend pronta ou deploy já realizado. Em repo vazio,
Angular/TS strict/SCSS conforme skill; em repo existente, preserve stack. O setup trabalha
offline por default; apply, deploy e chamadas de negócio reais exigem escopo autorizado.

## Conteúdo
- EXECUTAR.md/AGENTS.md: missão de execução única e regras.
- reference/: OpenAPI V2 original/derivado (9 operações browser), skill, handoff e auditoria.
- journeys/: J00–J09, 32 cenários, estados, privacidade, E2E, aceite local.
- tools/harness.py: inventário, contrato, checkpoints, fingerprint, gates e aceite.
- cloud/DEPLOYMENT.md: J10–J16, infra, integração, CI/CD, rollback, custo/segurança.
- cloud/terraform/: módulo S3 privado + CloudFront/OAC + role GitHub OIDC, exemplo isolado.
- cloud/workflows/: templates CI e rollback, a adaptar e pin ações antes de ativar.
- cloud/tools/: release.py (plan/publish/smoke/rollback), guard_plan.py, test_cloud.py,
  test_spa.cjs, cloud_status.py, validações auxiliares.
- cloud/CLOUD_MATRIX.md: 16 gates cloud e estados de entrega independentes.
- VALIDATION.md: resultados reais do pacote, limitações.

## Execução pelo agente
Usar Python 3.9+ e launcher do sistema (python, python3, py -3) a partir da raiz:
    python credit-intelligence-frontend-harness/tools/harness.py verify
    python credit-intelligence-frontend-harness/tools/harness.py init
    python credit-intelligence-frontend-harness/tools/harness.py status
    python credit-intelligence-frontend-harness/cloud/tools/test_cloud.py
   python credit-intelligence-frontend-harness/cloud/tools/test_evidence.py
    node credit-intelligence-frontend-harness/cloud/tools/test_spa.cjs

O agente configura os 9 gates reais em .local/gates.json; registra checkpoints e roda
run-gates, accept e cloud_status.py (com --require-full somente para aceite completo).
O estado local é isolado em .local/ e ignored. Evidências sanitizadas em docs/frontend-quality/.
Autotestes se limitam à mecânica; não comprovam app ou cloud.

## Observação sobre AWS
Backend existente não deve ser reprovisionado. O cloud frontend terá estado separado;
após CloudFront fornecer URL, alinhar callback/logout Cognito e CORS API/S3 no backend
IaC legítimo. Só após autorização/validação da conta, custos, origem e testes, ativar
auto-deploy de main. Não compartilhar token, CPF, segredo, plan/state ou PDFs reais.
