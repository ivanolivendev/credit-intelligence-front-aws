# Plano de implementação incremental — J00 a J09

Cada tarefa tem aceite evidenciável. Não confundir conclusão parcial com gate passado.
O agente pode implementar independentes enquanto existir bloqueio, mas checkpoints precisam
representar dependências. Use status BLOCKED/NONE/PASS conforme o relatório. Nos comandos
do harness os valores são `blocked`, `pending` e `passed`.

## J00 — Inventário e baseline
- Verificar raiz, alterações Git, package manager/lockfile, Node/Angular/TypeScript compatíveis,
  scripts, CI, arquitetura, bibliotecas, rotas, estado auth, test runner, browser disponível.
- Rodar testes/build existentes antes de editar. Registrar baseline e dívida anterior.
- Extrair contrato browser usando `verify`/ `init`; manter original V2 imutável.
- Configurar comandos de qualidade reais; se vazio, inicializar app Angular (sem substituir arquivos
  existentes): standalone, lazy routes por feature, strict e SCSS, pacote Lucide Angular.
  Adotar runner unitário/integrado, E2E Playwright ou equivalente existente e axe ou equivalente.
- Aceite: inventory + baseline + mapa de requisitos + tabela de dependências e gates definidos.

## J01 — Arquitetura, app shell e sistema visual
- Se repo vazio, preferir:
```text
src/app/
  core/
    auth/          # facade de sessão, adapters OIDC, guards/interceptors
    config/        # config pública validada
    http/          # error mapping e correlation ID; escopo API
    layout/        # shell acessível
  shared/
    ui/            # badges, botões, diálogo, empty/error, skeleton, inputs
    pipes/         # valores pt-BR, decimal e data
  features/
    session/       # login e callback (coerente com Cognito)
    proposals/
      data-access/ # DTOs, API, mappers, polling
      domain/      # elegibilidade de ações e view models, não cálculo de crédito
      pages/       # listagem, upload, detalhe
      ui/          # composição de telas
  styles/          # tokens, tipografia, estados
```
- Preserve arquitetura existente; deixe API desacoplada de componentes visuais; auth sem
  dependência de features; shared sem importar feature; sem chamadas HTTP em UI pura.
- Aplique integralmente skill: dark graphite, hierarquia financeira, Inter/Manrope,
  tabular nums, bordas sutis, Lucide, cores semânticas e contraste. Sidebar 240–264px
  desktop, drawer acessível em mobile. Componentes consistentes, navegação real.
- Português BR; moeda/decimal formatados conforme a moeda confirmada da demonstração;
  se não confirmada, "valor mensal" sem inventar moeda. Sem gráficos/dashboards vazios
  nem KPIs derivados de uma página como se fossem globais. Landing autenticada: lista.
- Aceite: shell responsivo, navegação funcional e token central, foco/labels/contraste testados.

## J02 — Cliente REST, autenticação e autorização
- Cliente estritamente tipado via OpenAPI browser; compatibilidade 3.1 verificada.
  Se generator não compatível, desenvolver adaptador tipado explícito com testes de contrato.
- Runtime config pública: base API, issuer, client ID, authority/Hosted UI, redirect/logout
  configurados exatamente, sem client secret. Exemplo não secreto e instruções no README.
- Implementar OIDC Authorization Code + PKCE S256 com biblioteca mantida e compatível.
  Validar state, nonce, issuer e lifecycle de sessão; não implementar cripto própria.
  Tokens de sessão preferencialmente em memória; estado temporário PKCE necessário ao redirect
  no armazenamento de sessão conforme biblioteca, remover ao final. Não localStorage de tokens.
  Se reload perder sessão, novo login; não usar refresh token persistido como remendo.
- Access token somente para origem/path API exatos; não anexar token/correlation ID a S3,
  OAuth, fontes ou outros hosts. Não seguir redirect arbitrário da API. Timeout e erros seguros.
- Guard autenticado e restrição de ações de admin (UX), nunca autorização final no cliente.
  Em logout/expiração limpar dados/cache/formulários, cancelar polling, evitar race de usuário.
  Tratar 401 (nova sessão), 403, 404, 409, 400, 503, mensagens não JSON e rede.
- Aceite: T01–T05; contratos testados, sem segredo, nenhum fetch direto ao birô/worker.

## J03 — Listagem e detalhe autorizado
- GET /proposals?page=0&size=20; paginação servidor, máximo 100, mais recentes primeiro.
  Atualizar a página atual ou anterior válida se esvaziar após arquivar; não buscar arquivadas.
  Exibir id funcional reduzido quando útil, data, estado extração/análise, birô, decisão.
  Criar links de detalhe pelo uuid, sem PII; cancelamento de busca ao trocar página/rota.
- Detail GET como snapshot autoritativo. Sem cache cruzado de sessão, stale responses
  ignoradas, refresh manual, status independente para cada etapa. Nunca tratar null como sucesso.
- Aceite: T06–T08, loading/empty/error/sem permissão, teclado e responsividade.

## J04 — Nova proposta e upload de PDF
- Seleção de PDF único; validação local de extensão conforme schema, MIME (file.type pode
  ser vazio em plataforma; validar assinatura e normalizar Content-Type), tamanho maior que zero e até 10 MiB
  e assinatura %PDF- como UX; servidor definitivo. Nunca carregar dados reais no ambiente demo.
- POST /proposals/uploads → 201 DRAFT → PUT binário à URL recebida, não usar form-data →
  submit sem body somente se PUT confirmado. Content-Type application/pdf; não enviar Bearer;
  object key e URL não aparecem na UI/log. Validar URL HTTPS em modo real, usar mock separado.
- Barra por etapa; progresso numérico só quando medido (senão indeterminado).
  URL expira em 300 s; não expor URL, não inventar renovação. Informar que novo fluxo
  pode deixar DRAFT lógico. Em resultado desconhecido, reconciliar GET antes de ação manual;
  se sem id por timeout de criação, não retry silencioso, orientar atualizar lista.
- Desabilitar duplo clique. Cancelamento de UI não promete cancelamento no backend.
- Aceite: T09–T13; validações e PUT/submit testados de ponta a ponta contra mock.

## J05 — Polling e revisão de dados extraídos
- Após 202, polling serial de GET detalhe; 2 s → backoff até 10 s, deadline sugerido
  120 s configurável; teste com fake clocks. Cancelar ao sair da rota, logout ou mudança id,
  não sobrepor requests e ignorar resultados tardios. Leituras podem retry limitado.
- Timeout da interface não altera o estado do backend; informar "processamento em andamento,
  tempo de acompanhamento excedido" e botão "Atualizar status". Terminar em COMPLETED/FAILED;
  em falha, mapear apenas códigos conhecidos para texto seguro e não iniciar analyze.
- Formulário revisável após extração COMPLETED: monthlyIncome, monthlyExpenses,
  monthlyObligations, requestedInstallment; numéricos finitos, não negativos, presentes;
  zero válido, nenhuma fórmula local de decisão. Não inventar valores faltantes.
  Preservar edição durante refresh; após conflito recarregar e reconciliar com detalhe.
- Aceite: T14–T17; eventos assíncronos acessíveis, testes de cancelamento e timeout.

## J06 — Birô e análise determinística
- Consulta manual (sem gatilho automático); CPF informado apenas para sandbox autorizado,
  validação conforme contrato; fixtures não são allowlist. Formulário efêmero, limpar
  ao concluir/sair, nunca enviar a URL, persistência nem telemetria. Não expor valores em erros.
- 202 AVAILABLE + referência somente; 503 indisponível e retry manual; nunca "limpo",
  nome, score, restrições, recomendação ou risco produzido localmente. Não bloquear cálculo
  pela ausência de birô se extração concluída (contrato não exige birô).
- POST analyze só explicitamente, extração COMPLETED e análise não iniciada, sem retry automático.
  Aceitar resultado imediato (number), reconciliar com GET (strings decimais).
  Renderizar capacidade, DTI, renda disponível se efetivamente retornadas; conservar precisão
  de exibição, DTI ratio→percentual, zero e capacidade negativa válidos.
  Não inventar interpretação de risco. Backend determina resultados.
- Aceite: T18–T22; impedir POST duplicado, erros seguros, cálculo e birô independentes.

## J07 — Explicação IA e decisão humana
- Dossiê e análiseStatus independentes. Polling após analyze até terminal, timeout cancelável.
  Explicação pendente/disponível/indisponível; texto puro (sem HTML, markup executável, links
  renderizados ou conteúdo interpretado como comandos). Destaque violeta "Gerado por IA";
  não fabricar confiança, evidências ou recomendação. Se não houver texto, exibir ausência.
- Cálculo persistido permanece visível caso Bedrock falhe; não rotular proposta reprovada
  por falha da IA. Habilitar decisão após extraction COMPLETED e cálculo persistido no GET
  (validar campos presentes incluindo zero e estado conhecido), sem requerer AVAILABLE.
- Aprovar/reprovar escolhidos por humano, modal com ação específica e confirmação,
  POST decision 200 sem body; refresh detalhe. Não oferecer histórico ou revisão
  de decisão já registrada sem autorização contratual comprovada. Em 409, leitura atualizada.
- Aceite: T23–T27; separação de cálculo/IA/decisão, sem decisão automática, XSS testado.

## J08 — Arquivamento e hardening
- Admin, confirmar ação e motivo obrigatório após trim, 1–512 caracteres, POST archive
  sem parse de corpo 200, refresh lista/navegação. Mensagem clara de arquivo lógico.
  Sem exclusão física, restauração, histórico ou listagem de arquivadas.
- Testar bypass de guard, servidor 403, perda de sessão, concorrência e coerência de UI.
  Não gerar permissões de aprovação/reprovação específicas ausentes de contrato.
- Revisão de segurança: riscos de XSS, URL externa, open redirects, vazamento via console,
  service worker/cache, proxy, map files, exception tracking/logs, screenshots e fixtures.
  Não versionar outputs sensíveis, HAR/trace com requests reais; secrets scan e dependencies.
- Aceite: T28–T32; correções verificadas.

## J09 — QA integrado, evidências, documentação e gates
- Executar matriz completa de testes, E2E desktop/tablet/mobile, accessibility automated
  + manual keyboard; revisar cada captura (sintética) e corrigir defeitos. Para screenshot
  não capturar CPF, renda/nome/documentos, token ou URL pré-assinada; usar skeleton,
  valores mascarados ou área não sensível e marcar fixture.
- WCAG 2.2 AA como alvo; não afirmar certificação com axe. Verificar focus trap/restore,
  contraste, screen-reader labels/live region, zoom 200%, reduced motion.
- Configurar CI com lockfile, versões compatíveis, install reprodutível, gates abaixo.
  Não reduzir thresholds existentes. Se ausentes: proposta inicial de 80% linhas e 70%
  branches nas features/core testáveis, com prioridade para regras de elegibilidade,
  auth/HTTP, mappers, upload/polling e erros; medir baseline e justificar exclusões de
  gerados/fixtures (não código de negócio). Não prometer 100%; manter cobertura
  e registrar gaps. Complexidade: preservar gate existente; caso inexistente, adotar
  regra lint proporcional (por exemplo 15 por função), justificar exceções.
  Mutation opcional se tooling já existir, não requisito para declarar PoC local.
- Gates mínimos: build produção, typecheck strict, lint/arquitetura, unit + cobertura,
  integração HTTP, contrato, E2E, a11y e security (scan de segredo e dependências com
  base disponível; se scanner remoto bloqueado, registrar BLOCKED e alternativa local).
- Rodar `harness.py run-gates` no código final. Criar os relatórios exigidos abaixo.
  Depois de revisar J09, registrar checkpoint e rodar `accept`.
- AWS: não realizar mutações, consultas/Bedrock ou deploy sem autorização explícita;
  documentar validações real vs mock em separado.

## Relatórios mínimos em docs/frontend-quality/
Crie arquivos novos sem sobrescrever documentação de outros contextos:
- `baseline.md`: inventário, gates antes, lacunas e decisões; sem dumps de ambiente.
- `traceability.md`: ID da matriz (todos T01–T32), endpoint, componente, teste/caminho, resultado,
  modo (offline/mock/real), evidência; diferenciar falhas e não executados.
- `qa.md`: resultados reais por gate, cobertura, cenários positivos/negativos,
  screenshots sintéticos redigidos ou justificativa, falhas corrigidas, verificação de a11y.
- `security.md`: revisão por superfície e evidência, dependências e limitações;
  nunca transcrever conteúdo sensível encontrado.
- `aws-validation.md`: PASS/FAIL/BLOCKED/NOT_RUN; URL/origem pública, dependências,
  autorização e escopo; listar separadamente login, CORS, upload, API, polling,
  birô, explicação, decisão e archive com resultado real. Nunca guardar segredo.
- `delivery.md`: arquitetura final, rotas reais, comandos de setup/dev/test, versão/commit,
  uso de mock (isolado), config pública, limites e pendências.

- `matrix.json`: registro legível por máquina com as chaves T01 até T32 e nenhum
  caso omitido. Cada valor segue este formato (exemplo ilustrativo, substituir por evidência real):
  ```json
  {
    "T01": {
      "status": "passed",
      "mode": "mock",
      "paths": ["src/app/core/auth/session.spec.ts"],
      "evidence": "Nome do caso executado e resultado sanitizado"
    }
  }
  ```
  Preencher os 32 cenários; status pending/blocked/failed se incompleto, passed apenas após
  verificação; mode offline/mock/manual-local/real. Paths são arquivos de teste ou relatório de
  revisão existentes, relativos à raiz. T32 pode passar em modo mock sem AWS; a validação
  real fica no relatório AWS separado. Não use este exemplo como se fosse resultado.

Arquivos não vazios não são suficientes: revisar o conteúdo por qualidade e veracidade.
O aceite automatizado verifica apenas gates executados, fingerprint, checkpoints, documentos e matriz de referências; não prova que os testes exercitam o requisito.
