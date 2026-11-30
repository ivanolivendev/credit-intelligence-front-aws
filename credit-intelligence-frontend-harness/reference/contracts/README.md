# Contratos REST e integração do navegador

`openapi.json` descreve o contrato REST do backend de referência. A API atualmente implantada no ambiente de demonstração está identificada em `docs/FRONTEND_HANDOFF.md`; confirme disponibilidade e versão antes de uma integração de browser. O `POST /proposals` é legado do harness local, deprecated e não faz parte do fluxo AWS.

## Fluxo

1. Cognito Hosted UI com Authorization Code + PKCE; usar access token como bearer.
2. `POST /proposals/uploads` cria DRAFT e retorna URL S3 pré-assinada.
3. Browser faz PUT do PDF sintético diretamente ao S3.
4. `POST /proposals/{id}/submit` valida objeto e inicia extração assíncrona.
5. `GET /proposals/{id}` é a fonte de detalhe/polling para extração, análise e explicação.
6. Birô e análise são ações explícitas; decisão é sempre humana.

## Estados

`status=COMPLETED` significa extração concluída. `analysisStatus` acompanha o trabalho de explicação; falha de Bedrock não apaga o cálculo determinístico. Consulte `FRONTEND_HANDOFF.md` para DTOs, transições e tratamento de erros detalhado.

## Browser/AWS

Terraform controla CORS da API e S3, callback/logout Cognito. Os defaults são de desenvolvimento local; outro host HTTPS precisa estar cadastrado antes do teste integrado. Não use `*`. O upload temporário não leva credenciais AWS ao browser.

## Limites do contrato

- Consult Center sandbox retorna `AVAILABLE` e referência; HTTP 503 representa indisponibilidade.
- Sem APIs para arquivadas, histórico, exclusão/cancelamento ou renovar URL de upload.
- Limite 10 MiB validado no submit após PUT.
- Erros de domínio usam `application/problem+json` quando aplicável; auth pode ter formato Spring Security.
- Mensagens assíncronas ficam sob `messages/`; não inserir CPF, documentos ou PII nos envelopes/logs.