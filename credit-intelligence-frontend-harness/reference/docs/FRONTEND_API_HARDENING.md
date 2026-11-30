# Frontend hardening brief — Credit Intelligence

**Referência:** backend `main` no commit `9db815d` (30/11/2026). Este brief orienta uma implementação num repositório frontend existente. Não presume framework, design system ou infraestrutura adicional.

## Instrução de execução para a IA frontend

1. Inspecione o repositório de destino antes de editar: stack/versões, rotas existentes, convenções, autenticação, testes, CI, acessibilidade e referências visuais. Preserve as decisões e padrões existentes.
2. Use `contracts/openapi.json` e `FRONTEND_HANDOFF.md` como contrato. O `POST /proposals` legado está marcado deprecated/local-only: exclua-o de telas e do cliente gerado. Não crie rotas por inferência.
3. Faça uma matriz rastreável: requisito → rota/DTO/estado → componente → teste. Implemente em fatias verticais integradas; mantenha build e gates do projeto ativos.
4. Entregue execução local, configuração de ambiente sem segredos, testes, limitações conhecidas e evidências das jornadas. Liste qualquer dependência externa ou configuração AWS que impeça testar no browser.

## Critérios funcionais obrigatórios

- **Sessão:** Cognito Hosted UI Authorization Code + PKCE S256; callback valida `state` e `nonce`; API recebe access token. Logout limpa a sessão local e usa URL de logout configurada. Nunca usar fluxo de senha, client secret no browser ou ID token como bearer.
- **Permissões:** analyst vê suas propostas; admin lista todas e pode arquivar. Guardas de interface melhoram UX, mas respostas 401/403 do servidor são autoritativas.
- **Lista/detalhe:** paginação, estados carregando/vazio/erro, atualização e navegação por teclado. `GET /proposals` omite arquivadas; não simular busca de arquivadas ou histórico inexistente.
- **Upload:** validar extensão/MIME/tamanho na interface como UX; API cria DRAFT; PUT binário direto à URL S3; depois submit. URL temporária expira em 300 s e deve ser mascarada em logs/telemetria. A validação definitiva de tamanho (10 MiB), tipo e assinatura ocorre no submit, após upload.
- **Extração:** após submit 202, consultar o detalhe Java até extração COMPLETED/FAILED com backoff e timeout visível. Não usar DynamoDB/status operacional diretamente. Em falha, mostrar erro seguro e bloquear análise.
- **Dados financeiros:** preencher com extração e permitir revisão do analista. Cálculo só começa após ação explícita. Mostrar capacidade e relação dívida/renda retornadas pelo backend.
- **Explicação:** mostrar pendente/disponível/indisponível separadamente. `analysisStatus=FAILED` ou `explanationStatus=UNAVAILABLE` descreve falha da explicação Bedrock; o cálculo determinístico pode continuar disponível.
- **Birô:** ação explícita; CPF não vai em URL, logs, analytics, armazenamento persistente ou mensagem de erro. Exibir somente `AVAILABLE`/referência. HTTP 503 é indisponibilidade, não resultado “limpo”. Fixtures de smoke não são allowlist.
- **Decisão:** humano escolhe APPROVED/REJECTED; confirmação explícita e atualização do detalhe. Requer extração concluída e cálculo persistido, não conclusão de Bedrock. Não inferir decisão a partir de score/explicação.
- **Arquivo administrativo:** confirmação e motivo obrigatório (1–512 chars); trata-se de arquivamento lógico auditado, não exclusão. Não oferecer restaurar/excluir fisicamente.

## Segurança e privacidade

- Sem credenciais AWS no cliente. Nunca colocar chave Consult Center, senha, client secret, access token, CPF, renda, nome, PDF ou presigned URL em logs, analytics, URLs navegáveis, screenshots ou dados de teste versionados.
- Configuração pública (API base, Cognito issuer/client ID/redirect URI) por ambiente. `VITE_*`/equivalente não é armazenamento secreto.
- Redigir ou omitir campos sensíveis em telemetria e exceções; usar correlation ID aleatório sem PII. Explicação do modelo deve ser renderizada como texto, nunca HTML executável.
- Não repetir automaticamente mutações de upload/submit/analyze/bureau/decision/archive. Para chamadas de leitura, retries limitados com cancelamento e backoff.
- Dependências: usar lockfile, verificar advisories pelo pipeline existente e não introduzir biblioteca sem necessidade. Nenhum dado real em fixtures.

## Acessibilidade e experiência

- WCAG 2.2 AA como alvo de implementação: semântica HTML, labels/instruções, foco visível e restaurado em diálogos, teclado completo, contraste, mensagens associadas a campos e anúncios de estados assíncronos via live region.
- Estado não pode depender só de cor. Respeitar redução de movimento, zoom e largura móvel; tabela deve ter alternativa responsiva acessível.
- Cada jornada tem loading, empty, success, recoverable error e terminal error definidos. Evitar botões que permanecem habilitados durante mutação ou duplo submit.

## Plano de validação e aceite

| Jornada/gate | Evidência mínima de aceite |
|---|---|
| Contrato | Cliente tipado/requests compatíveis com OpenAPI; `/proposals` legado excluído do fluxo; nenhum endpoint inventado. |
| Autenticação | Login/callback/logout PKCE; bearer access token; 401/403, sessão expirada e role testados sem credenciais reais versionadas. |
| Lista/detalhe | Paginação, escopo de propriedade, estados vazios/erro e sem dados de proposta de outra pessoa. |
| Upload | PDF sintético, PUT direto S3, submit; MIME/assinatura/tamanho inválidos tratados; URL expirada apresentada com recuperação segura. |
| Assíncrono | Polling com cancelamento/backoff e limites; extração concluída e falha; explicação pending/available/unavailable. |
| Birô/análise/decisão | 202/503 do sandbox; fórmula exibida conforme retorno Java; decisão manual; Bedrock indisponível não bloqueia decisão válida. |
| Admin | Archive autorizado, confirmação, validação do motivo, 403 para analyst e atualização da lista. |
| Qualidade | Build/typecheck/lint/testes existentes verdes; E2E das jornadas principais; revisão teclado/leitor de tela e visual em desktop/tablet/mobile. |
| Segurança | Varredura de segredos e PII em bundle/logs/fixtures; dependências verificadas pelo gate existente; sem erros de console em jornadas. |

Use os gates e metas de cobertura que já existem no frontend. Se não houver, proponha valores com justificativa e implemente gates proporcionais; não invente um percentual de cobertura universal nem afrouxe pipeline para obter verde. Capture evidências nos artefatos do projeto sem incluir tokens, CPFs ou PDFs reais.

## Dependências de configuração para teste real no navegador

A referência AWS atual usa `us-east-2`; detalhes e URLs estão em `FRONTEND_HANDOFF.md`. Os defaults Terraform listados são localhost 3000/4200. Para outra origem, alguém com acesso ao repositório/configuração AWS precisa adicionar origem CORS da API e S3 e callback/logout exatos do Cognito, aplicar e validar. Não assumir que um domínio de produção já está liberado. Smoke de Postman não prova o fluxo OAuth PKCE no browser.

## Limitações de backend conhecidas (não tentar corrigir no frontend)

- Sem refresh de URL de upload, exclusão/cancelamento, listagem de arquivadas ou histórico de decisões.
- O limite de 10 MiB é verificado no submit, após o PUT.
- Consult Center devolve somente disponibilidade e referência; comportamento real depende do sandbox.
- O endpoint legado `POST /proposals` é local-only/deprecated.
- CORS/callbacks de um novo host frontend precisam de configuração e deploy AWS.

## Fora de escopo

Não alterar arquitetura/backend/AWS, não adicionar novas regras de crédito, integração direta ao birô, fluxo real de dados pessoais, infraestrutura paga ou framework visual por preferência da IA frontend. Registre bloqueios e solicite decisões somente quando forem de produto/segurança e não puderem ser inferidas do contrato.