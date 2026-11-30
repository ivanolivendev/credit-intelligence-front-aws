# Matriz mínima de testes/aceite (32 cenários)

Mapeie os IDs para código e evidência no repositório destino. Teste por comportamento,
não teste apenas se componente existe. Fixtures sintéticas; endpoints simulados
interceptados no browser ou transport adapter de teste, não servidor fake no modo real.

| ID | Fonte/rota | Cenário verificável |
|---|---|---|
| T01 | Cognito OAuth | Login Authorization Code, PKCE S256; biblioteca valida state/nonce; callback rejeita inválidos; redirect URI exata e sem open redirect. |
| T02 | REST auth | Authorization usa access token, não ID token; escopo apenas API; nunca envia ao S3; headers e X-Correlation-Id corretos. |
| T03 | Sessão | Logout limpa estado e polling, troca de usuário sem cache anterior; 401 não reenvia mutação, volta login; expiração segura. |
| T04 | RBAC | Analyst/admin UI; chamada não autorizada tratada mesmo com guard burlado; 403 autoritativo. |
| T05 | OpenAPI | Cliente/adapter corresponde às 9 operações Java permitidas, schemas e métodos; sem POST /proposals, rotas inferidas ou acesso Python/birô. |
| T06 | GET /proposals | Lista paginada, page/size, total pages, ordenação servidor, atualização, loading/empty/error. |
| T07 | GET detail | 404 genérico sem revelar escopo; 401/403 tratados; troca de rota e respostas obsoletas descartadas. |
| T08 | Summary/detail | Campos ausentes e null; status independentes, decision null não aprovação; página não revela dados de outro usuário. |
| T09 | Upload | Arquivo sintético válido (.pdf, MIME, assinatura, tamanho); rejeitar inválido/zero/>10MiB; erros associados ao campo. |
| T10 | POST uploads / PUT | 201 DRAFT, PUT binário application/pdf sem JWT; somente submit após PUT bem-sucedido. |
| T11 | POST submit | 202 PENDING, 400 assinatura/tamanho e 409 estado; botões bloqueados durante mutação. |
| T12 | Upload expirado | Sem retry automático/refresh inventado; explicar novo fluxo e DRAFT restante; falha PUT não faz submit. |
| T13 | Erros/rede | 503/timeout/incerteza em cada mutação; reconciliar GET e confirmar tentativa manual sem duplicar. |
| T14 | Poll extração | PENDING→COMPLETED; polling serial com backoff e deadline; leitura detail não DynamoDB. |
| T15 | Poll falha | PENDING→FAILED erro seguro; analyze bloqueado. |
| T16 | Poll cancelamento | timeout visível e refresh manual; navegação/alteração id/logout cancelam; sem timer ou resposta atrasada. |
| T17 | FinancialInputs | quatro valores revistos, zero aceito, inválidos/ausentes rejeitados; edição persistida durante refresh local. |
| T18 | POST bureau | Só ação manual; 202 AVAILABLE/reference, sem score/relatório/allowlist, limpar CPF, não persistir nem vazar. |
| T19 | POST bureau | 503 indisponível; retry manual, não representa "sem restrições"; 400/403/404 seguros. |
| T20 | POST analyze | Exige extração COMPLETED; não depende de birô; somente clique explícito; não duplicar; conflito 409 reconcilia. |
| T21 | Dossiê | Conservar valores retornados do Java (POST number, GET string), zero, negativo e DTI ratio em %; não recalcular decisão. |
| T22 | Resposta inválida | Campos financeiros faltantes/nulos ou formato inválido não viram zero nem habilitam decisão indevida. |
| T23 | Poll IA | PENDING→AVAILABLE, explicação rotulada IA e texto, sem confiança fabricada; cancelamento/timeout. |
| T24 | Poll IA falha | FAILED/UNAVAILABLE mantém números válidos; sem decisão automática/score, sem retry analyze. |
| T25 | POST decision | Sem cálculo persistido não disponibilizar; cálculo válido com Bedrock pendente/falha permite confirmar humano. |
| T26 | POST decision | APPROVED e REJECTED separadamente, confirmação/cancelar, 200 vazio, refetch, conflito 409. |
| T27 | Conteúdo IA | Texto malicioso com tags/script renderizado como texto, não executado nem usado para decisão. |
| T28 | POST archive | Admin, motivo trim 1–512, confirmar, 200 vazio, lista atualizada, sem restauração; analyst recebe 403. |
| T29 | Privacidade | Nenhum JWT, CPF, nome/renda, PDF, presigned URL ou key sensível em log/bundle/telemetria/storage/artefatos. Mock separado. |
| T30 | Estados HTTP | 400/401/403/404/409/503/problem+json/não JSON/rede; mensagem segura, retry só quando permitido e sem repetição automática de mutações. |
| T31 | Visual/a11y | Tokens/contraste, responsivo 1440/768/390, zoom, teclado, foco do diálogo, live regions, reduced motion, erros legíveis. |
| T32 | Integração | Jornada E2E mock separada (auth simulada→lista→upload→extração→review→birô→analyze→IA→decisão→archive admin), jornadas negativas e teste real AWS separado, quando autorizado. |

## Roteiro de jornada AWS (opcional e condicionado)
1. Verificar API pública, origem e callback/logout exatos realmente cadastrados; não alterar Terraform.
2. Sessão sintética autorizada por Hosted UI; confirmar access token usado via teste que não registra valor.
3. Se autorização de consumo/mutações concedida, PDF sintético adequado ao parser real (obter fixture
   oficial do backend, ausente nesta entrega); criar/PUT/submit e aguardar detalhe.
4. Consulta sandbox explícita somente se fixture e autorização disponíveis; habilitar analyze após revisão;
   aguardar resultados reais; decidir explicitamente como ação humana de demo; admin arquiva se autorizado.
5. Evidenciar resultados sanitizados. 401/403, CORS e indisponibilidade são riscos externos, não "verde".
   Sem conta de teste, fixture real autorizada, callback e permissão, marcar NOT_RUN/BLOCKED.
