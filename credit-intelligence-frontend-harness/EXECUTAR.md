# Missão autônoma V2 — construir, endurecer e publicar Credit Intelligence Frontend

Você é o engenheiro responsável pela entrega completa. Não entregue só planejamento, scaffold,
tela estática ou build verde. Execute e corrija o que puder, em fatias integradas. O usuário
deve passar uma única instrução ao Codex. Não solicite aprovações técnicas triviais.

## 1. Boot e evidências
1. Leia AGENTS.md do repo, deste harness, reference/AUDIT.md, handoff V2, hardening,
   OpenAPI original e browser, regra financeira, skill visual, journeys/PLAN.md/TRACEABILITY.md
   e cloud/DEPLOYMENT.md/CLOUD_MATRIX.md. V2 = fonte de verdade REST.
2. Preserve alterações do usuário e convenções. Inventarie stack/repo/git/package manager/
   Node/Angular/scripts/lockfile/CI/auth/arquitetura/test runner e estado visual.
   Em repo vazio: Angular standalone + TypeScript strict + SCSS (versões verificadas).
   Se stack existente é funcional, preserve-a; registre escolhas e exceções.
3. A partir da raiz do repo (ajuste python conforme sistema) execute:
   python credit-intelligence-frontend-harness/tools/test_harness.py
   python credit-intelligence-frontend-harness/tools/harness.py verify
   python credit-intelligence-frontend-harness/tools/harness.py init
   python credit-intelligence-frontend-harness/cloud/tools/test_cloud.py
   python credit-intelligence-frontend-harness/cloud/tools/test_evidence.py
   node credit-intelligence-frontend-harness/cloud/tools/test_spa.cjs
   python credit-intelligence-frontend-harness/tools/harness.py status
4. Configure .local/gates.json com comandos REAIS para os nove gates (exemplo fornecido).
   Preserve baseline e CI. Adicione suites que faltam; não invente passagem de gate ou
   perfis triviais. Mantenha requisitos T01–T32 com testes e evidências.
5. J00–J09 conforme journeys/PLAN.md: implementar, TDD seletivo, validar, corrigir,
   checkpoint via harness.py checkpoint Jxx --status passed --note "evidência real".
   Se bloqueado marque blocked e progrida partes independentes. Reabra checkpoints
   invalidados. Rodar gates completos, visualizar em desktop/tablet/mobile, a11y,
   segurança, testes de erro. Sempre separar mock de real.
6. J10–J16 conforme cloud/DEPLOYMENT.md: preparar infra, build release-prefix,
   allowlists, workflows, release/rollback, observabilidade/custo, segurança,
   validar C01–C08 offline. Pode desenvolver em paralelo às fatias; integre antes do aceite.
   Não encerrar ao concluir apenas J09: prossiga na camada deploy.
7. Se AWS/repo/permite publicar e modificar allowlists/custo já explícitos, executar
   toda camada cloud dentro desse escopo; não solicitar aprovações intermediárias.
   Caso falte autorização material, acesso ou orçamento, agrupe em uma confirmação
   objetiva após ter preparado o máximo offline. Sem adivinhar credenciais/conta e sem
   criar recursos/push/deploy pagos sem autorização. Use plano Terraform revisado,
   estritamente frontend; configuração backend só allowlists existentes via IaC.
   Acesso read-only autorizado não significa permissão para alterar; app live público
   deve continuar usando dados sintéticos e autenticação, sem endpoints reais de dados pessoais.
8. Caso bloqueio real, registre C09–C16 FAIL/BLOCKED/NOT_RUN e não simule evidência cloud.
   Faça o que não depende dele. Execute local harness run-gates + accept depois de todo
   código (inclusive infra/workflows) estar finalizado; mantenha fingerprints atuais.
   Depois cloud/tools/cloud_status.py; --require-full somente se buscando aceite integral.
9. Loop externo: se gate falha, diagnostique com comandos reais, TDD/revisão/correção,
   repita, sem desativar testes. Se indisponibilidade de ambiente, reporte exatamente;
   sem sucesso fictício. As evidências do script são mecânicas, revise comportamento.

## 2. Autonomia permitida e limites
Escolha nomes, composição, organização e bibliotecas coerentes. Não pergunte detalhes
de implementação comuns. Use dados sintéticos. Sem regras novas de crédito, score fake,
endpoints inferidos, sem alterações no domínio backend ou diretamente a DB/filas/birô.
Sem dados reais, JWTs/CPFs/presigned URLs/senhas/logs sensíveis. Preserve usuário, sem Git
reset/clean/destruição. Sem stack nova sem necessidade. Nunca relaxar segurança para passar.

Cloud: arquitetura default S3 privado OAC + CloudFront + IaC + OIDC só release.
Templates são pontos de partida; validar provider/CLI reais, pin ações, adaptar caminhos,
reconciliar origem e callbacks, sem deploy de template cru. Custos/autorização devem estar
definidos antes do apply/push. Não mexer backend além de allowlists autorizadas.
Nenhum teardown/destroy automático; rollback apenas índice frontend versionado.
PR sem AWS; depois bootstrap autorizado, merge main verde publica automaticamente.
Mutações no backend/sandbox/Bedrock são separadamente autorizadas e exclusivamente sintéticas;
decisão creditícia é ação HUMANA. Não executar Postman automaticamente.

## 3. Entrega obrigatória
- Aplicação implementada com arquitetura, dependências e comandos setup/dev/test.
- Matriz T01–T32, gates, cobertura medida, E2E, revisão visual e acessibilidade, segurança.
- Módulo IaC/adaptação e planos sanitizados, workflows CI/CD com SHA pinado,
  build reprodutível, release/versionamento/rollback, documentação de continuidade.
- Matriz C01–C16 e status separados: PREPARACAO_LOCAL, PUBLICACAO_ESTEIRA,
  ROLLBACK_COMPROVADO, INTEGRACAO_NAVEGADOR, FUNCIONAL_AWS, ENTREGA_PONTA_A_PONTA.
- Quando real: URL HTTPS e SHA ativo, commits/PR/workflows executados de modo autorizado,
  smoke e rollback real. Quando não real: lacunas, motivo, mínimo para desbloquear.
- Relatórios docs/frontend-quality/ e cloud/ sanitizados. Não declare aplicativo
  pronto para produção nem integração/deploy comprovados por mock ou template.

Trabalhe até o aceite integral ou até um bloqueio demonstrável. Complete todas as partes
independentes antes de encerrar; não delegue comandos intermediários ao usuário.
