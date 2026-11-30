# Handoff técnico para o frontend Credit Intelligence

**Atualizado em:** 30/11/2026
**Backend de referência:** `main` no commit `9db815d`
**Escopo:** construir e endurecer o frontend usando o backend implantado; não inventar endpoints ou regras.

## 1. Orientação para a IA que vai implementar

Antes de alterar código, inventarie o repositório do frontend: framework e versão, rotas, design system, autenticação, variáveis de ambiente, CI e testes. Reaproveite o que existir. Não imponha Angular, React, paleta ou componentes sem verificar o projeto de destino.

Use `contracts/openapi.json` como contrato REST e confira qualquer divergência com este documento. A collection Postman é material de exploração; ela não substitui o OpenAPI. Marque cada tela como integrada somente quando usar uma rota real.

## 2. Produto e fronteiras

- PoC demonstrativa para analistas; use exclusivamente os PDFs e dados sintéticos previstos para demonstração.
- Java/Credit Core é a fonte de verdade para propostas, propriedade, cálculos e decisões. Python faz extração e explicação auxiliar.
- Uma análise financeira não aprova nem reprova automaticamente. Apenas um analista autenticado registra `APPROVED` ou `REJECTED`.
- Consult Center é acessado pelo backend em sandbox. O frontend nunca chama o fornecedor nem recebe seu `APITOKEN`.
- A resposta do birô contém apenas `AVAILABLE` e uma referência. Não há score, relatório de restrições ou detalhes de consulta no contrato.

## 3. Ambiente implantado e configuração de navegador

| Item | Valor conhecido |
|---|---|
| API base atual | `https://u0wm6bal2a.execute-api.us-east-2.amazonaws.com` |
| Região AWS | `us-east-2` |
| Cognito User Pool | `us-east-2_SjumT3qQB` |
| App Client público | `5ee1lh6ag4lofdbsed4jdigg7r` |
| Issuer JWT | `https://cognito-idp.us-east-2.amazonaws.com/us-east-2_SjumT3qQB` |
| Hosted UI base | `https://credit-intelligence-526808519005-us-east-2.auth.us-east-2.amazoncognito.com` |
| CORS/callbacks locais configurados | `http://localhost:3000` e `http://localhost:4200` |

URLs de API e Cognito podem mudar se a infraestrutura for recriada. Mantenha-as em configuração por ambiente, sem segredos compilados no bundle. Para outra origem, inclua a origem exata no CORS da API e do bucket S3 e as URLs exatas de callback/logout no app client Cognito antes do deploy. Não use `*`.

### Login

- Use Hosted UI Cognito com OAuth **Authorization Code + PKCE (S256)** e uma biblioteca Cognito mantida pelo projeto frontend.
- Scopes configurados: `openid email profile`; o app client é público e não tem client secret.
- Envie `Authorization: Bearer <access-token>` à API. O backend valida `token_use=access`, issuer e client/audience. Não envie ID token no lugar do access token.
- Grupos Cognito: `analyst` e `admin`, convertidos em `ROLE_ANALYST` e `ROLE_ADMIN`.
- Analistas leem e alteram apenas suas propostas. Arquivamento exige `admin`. A UI pode ocultar ações, mas autorização final sempre vem do servidor.
- Não use `USER_PASSWORD_AUTH` no navegador. Não salve senha. Prefira manter tokens em memória e nunca os registre em logs.
- `GET /actuator/health` é público. Métricas e endpoints operacionais não são telas de produto.

## 4. Endpoints reais

Todas as rotas abaixo usam a API base. As rotas `/proposals/**` exigem JWT, exceto que `/proposals` legado é **local-only** e não deve ser usado no frontend AWS.

| Método e rota | Permissão | Resultado e observação |
|---|---|---|
| `GET /actuator/health` | Público | `200`, `{"status":"UP"}`. Só health check. |
| `GET /proposals?page=0&size=20` | analyst/admin | Página de propostas não arquivadas, mais recentes primeiro. Default `page=0`, `size=20`; `size` máximo 100. Analista vê as próprias; admin vê todas. |
| `POST /proposals/uploads` | analyst/admin | `201`; cria `DRAFT` e devolve URL PUT S3 pré-assinada, válida por 300 s. |
| `PUT <uploadUrl>` | URL temporária | Enviar bytes PDF diretamente ao S3 com `Content-Type: application/pdf`. Não enviar ao API Gateway. |
| `POST /proposals/{id}/submit` | analyst/admin | `202`; verifica PDF no S3 e inicia extração assíncrona. |
| `GET /proposals/{id}` | analyst/admin | Detalhe autorizado; fonte de verdade para polling de extração e análise. |
| `POST /proposals/{id}/bureau` | analyst/admin | `202`; consulta manual no Consult Center sandbox. Corpo `{"cpf":"..."}`. CPF nunca deve ir em URL/log/analytics. |
| `POST /proposals/{id}/analyze` | analyst/admin | `200`; cálculo determinístico síncrono e solicitação de explicação Bedrock assíncrona. Só após extração concluída. |
| `POST /proposals/{id}/decision` | analyst/admin | `200` sem corpo; grava decisão humana `APPROVED` ou `REJECTED`. |
| `POST /proposals/{id}/archive` | Somente admin | `200` sem corpo; arquivamento lógico/auditado, corpo com motivo de 1 a 512 caracteres. Não é exclusão física. |

### Criar e enviar PDF

1. `POST /proposals/uploads` com `{"fileName":"application.pdf","contentType":"application/pdf"}`.
2. A resposta tem `proposalId`, `status: DRAFT`, `documentKey`, `uploadUrl` e `expiresInSeconds: 300`.
3. Faça `PUT` do arquivo binário para `uploadUrl`, com `Content-Type: application/pdf`. A URL é temporária e deve ser tratada como segredo/capacidade de upload; nunca a registre.
4. `POST /proposals/{proposalId}/submit` sem corpo. Resposta `202` com `status: PENDING` e `extractionStatus: PENDING`.

O submit valida tipo, assinatura `%PDF-` e tamanho de até 10 MiB, mas **depois** do PUT: um arquivo maior pode ocupar S3 antes de ser rejeitado. A API não tem rota para renovar URL expirada nem para apagar o objeto/proposta. Se a URL expirar, inicie um novo fluxo e informe essa limitação; não improvise endpoint.

### Listagem e detalhe

`GET /proposals` retorna `items`, `page`, `size`, `totalElements`, `totalPages`. Cada item é resumo e não inclui dossiê. `GET /proposals/{id}` inclui `extractedData` e `dossier` quando existem. Não há endpoint para listar propostas arquivadas nem para consultar histórico de decisões.

Campos centrais do detalhe:

- `status`: `DRAFT`, `PENDING`, `COMPLETED`. `COMPLETED` significa **extração** concluída.
- `extractionStatus`: `NOT_STARTED`, `PENDING`, `COMPLETED`, `FAILED`; `extractionErrorCode` pode vir em falha.
- `extractedData`: quatro números normalizados, ou `null`; devem ser revisados/editados pelo analista antes de analisar.
- `analysisStatus`: `NOT_STARTED`, `PENDING`, `COMPLETED`, `FAILED`.
- `dossier`: valores determinísticos e `explanationStatus` (`PENDING`, `AVAILABLE`, `UNAVAILABLE`), com `explanation` quando disponível.
- `bureau`: `null` ou `{ "status":"AVAILABLE", "reference":"..." }`.
- `decision`: `null`, `APPROVED` ou `REJECTED`; `archivedAt` pode ser `null` ou data ISO-8601.

**Semântica importante:** `analysisStatus` acompanha o processamento da explicação. `analysisStatus=FAILED`/`explanationStatus=UNAVAILABLE` significa que a explicação Bedrock falhou; não significa que o cálculo determinístico deixou de existir. Mostre `dossier.capacity` e `dossier.debtToIncomeRatio` se presentes, mesmo quando a explicação estiver indisponível.

### Polling assíncrono

- Após submit, consulte `GET /proposals/{id}` até `extractionStatus=COMPLETED` ou `FAILED`. Use backoff (por exemplo, 2–3 s crescendo até 10 s) e timeout de UI explícito.
- A leitura do estado operacional DynamoDB não é o contrato do browser: espere o estado persistido pelo Java no endpoint de detalhe.
- Em `FAILED`, apresente `extractionErrorCode` de forma amigável e bloqueie a ação de análise.
- Após extração concluída, permita revisar os valores e então chamar `/analyze` explicitamente.
- `/analyze` retorna imediatamente o cálculo e `explanationStatus=PENDING`. Faça polling de detalhe para `analysisStatus`/`dossier.explanationStatus`.
- Uma segunda chamada de análise é rejeitada para evitar duplicar a chamada Bedrock. Desabilite duplo clique e não tente retry cego.

### Análise, birô e decisão

Corpo de análise:

```json
{
  "monthlyIncome": 5000,
  "monthlyExpenses": 1200,
  "monthlyObligations": 800,
  "requestedInstallment": 1000
}
```

Corpo de decisão: `{"decision":"APPROVED"}` ou `{"decision":"REJECTED"}`. Peça confirmação antes de enviar; em sucesso, atualize a proposta. A decisão exige extração concluída e cálculo determinístico persistido, mas não exige explicação Bedrock disponível.

A consulta ao birô é uma ação manual. O backend aceita CPF conforme a validação do sandbox; os três CPFs publicados são **apenas fixtures de smoke**, não uma allowlist. A resposta não contém score ou dados de restrições. `503` é indisponibilidade, nunca “sem restrições”.

## 5. Estados HTTP e apresentação de erros

- `400`: entrada inválida, PDF/metadados inválidos ou validação de domínio.
- `401`: sessão ausente/expirada; solicite novo login e evite repetir automaticamente mutações.
- `403`: papel/grupo sem permissão.
- `404`: proposta ausente ou fora do escopo do analista; não revele se pertence a outra pessoa.
- `409`: transição de estado inválida, duplicidade/análise já iniciada ou submit incompatível.
- `503`: dependência indisponível (em especial Consult Center); ofereça retry manual quando apropriado.
- Problemas de domínio usam `application/problem+json` quando aplicável (`type`, `title`, `status`, `detail`, `instance`). Respostas de auth do Spring podem ter outro formato.
- Envie `X-Correlation-Id` por operação para suporte. Use UUID aleatório; não inclua CPF, JWT, nome, renda ou conteúdo.

## 6. Segurança, privacidade e acessibilidade

- Não inclua senha, JWT, segredo AWS, `APITOKEN`, CPF real ou PDF real no pacote, bundle, teste versionado, analytics ou screenshot.
- Não guarde CPF completo após a consulta; não use CPF, nome, valores financeiros ou explicações como telemetria/URL.
- Trate `uploadUrl` e access token como segredos. Não mostre `documentKey` como identificador funcional.
- Renderize explicação como texto, não HTML; nunca execute conteúdo do modelo.
- Não apresente `decision: null` como aprovação. Não use a resposta de Bedrock como decisão.
- Estados acessíveis para carregando, vazio, erro, falha recuperável, indisponibilidade, sessão expirada e sem permissão; teclado, foco de modal, leitor de tela e status não dependentes só de cor.
- Confirme decisão e arquivamento; evite duplo envio e retry automático de mutações.

## 7. Limites conhecidos que devem aparecer na implementação

1. PUT pré-assinado não limita o tamanho antes do armazenamento; limite de 10 MiB é aplicado no submit.
2. Não existe endpoint de refresh da URL de upload, cancelamento/exclusão, listagem de arquivadas ou histórico de decisões.
3. Birô entrega disponibilidade e referência apenas.
4. `POST /proposals` é legado do harness local: embora apareça no OpenAPI, não é o fluxo da AWS e chamadas autenticadas são rejeitadas. Não gerar tela/cliente a partir dele; use `/proposals/uploads`.
5. O pacote não define design system; a IA deve inspecionar as referências e o repositório frontend antes de fixar visual/tecnologia.

## 8. Arquivos de referência neste pacote

- `contracts/openapi.json`: contrato REST e schemas.
- `contracts/FINANCIAL_RULES.md`: fórmula exata da PoC.
- `postman/Credit-Intelligence.postman_collection.json` e `postman/Credit-Intelligence-AWS.postman_environment.json`: coleção e ambiente com variáveis secretas vazias; não compartilhe export com tokens/senha preenchidos.
- `DECISIONS.md`: decisões de produto/arquitetura aprovadas. Use apenas as decisões pertinentes; código e OpenAPI atuais descrevem o estado implantado.
