# Auditoria das entradas e resolução de divergências

**Fontes inspecionadas:** handoff V2 de 30/11/2026; handoff original de 30/11; SKILL.md visual.
A inspeção é documental; não executou backend, API AWS, Postman nem frontend real.
Não há código-fonte do frontend entre os três anexos.

| Achado | Resolução do harness |
|---|---|
| V1 arquitetura antiga: análise automática depois do birô, COMPLETED como dossiê pronto | V2 prevalece: análise explícita após extração COMPLETED; proposta COMPLETED significa extração, não aprovação. |
| V1 OpenAPI reduzido e demo antiga sem GET | V2 descreve listagem paginada e detalhe. Não carregar contratos antigos. |
| OpenAPI V2 tem 10 operações HTTP: 9 utilizáveis pelo browser (inclui health) e 1 POST legado | Derivar contrato browser removendo somente POST /proposals; manter GET. S3 PUT e endpoints OAuth são externos ao contrato Java. |
| V2 docs mencionam DECISIONS.md e messages/ não entregues na V2 | V1 decisões servem apenas como histórico; nenhuma dependência para browser. Não copiar código Java/Python ou schemas de filas; fronteira REST suficiente. |
| Skill cita clientes, score, risco, históricos e métricas como exemplos | Não criar telas/indicadores sem dados reais do contrato. Sidebar só destinos válidos. |
| Skill recomenda violeta para IA e para botão primário | Violeta estritamente para funcionalidade de IA (inclui solicitação explícita de análise/explicação); ações operacionais neutras/ciano, estados de risco semânticos com texto. Ajustar contraste se necessário. |
| Dossiê no GET contém decimais string; resposta do POST analyze contém number | Modelos distintos; formatação sem recomputar regra, sem truncar capacidade negativa, sem confundir 0 com ausente. DTI é razão, apresentar porcentagem (ex.: 0,36 → 36%). Renda zero respeita retorno Java; não gerar diagnóstico. |
| Dossiê tem propriedades opcionais, nullable; summary não contém dossier | Não tratar ausência como zero, sucesso ou decisão. Modelar unknown/indisponível; não preencher por inferência. |
| OpenAPI possui schemas 3.1 (any/null/allOf/const) e não tem operationId uniforme | Gerador compatível com 3.1 ou cliente tipado de superfície enxuta; validar tipos e requests, sem modificar original. |
| OpenAPI não lista 403 em toda rota protegida; auth pode retornar outro formato | Tratar 401/403, erros não JSON, 404 sem revelar propriedade; servidor soberano. |
| V2 menciona admin e analyst em endpoints; V1 arquitetura não pressupõe aprovação por admin | Não presumir direito por grupo isolado além do contrato; respeitar comportamento do backend, nunca promover papel na UI. |
| Documentação informa origens localhost:3000/4200, mas não confirma URL exata de callback/logout | Escolher 4200 para Angular quando viável; verificar URI exata realmente cadastrada. Não assumir /auth/callback nem usar query redirect aberta. |
| Postman inclui login por senha apenas para smoke, fixtures CPF e variáveis públicas/preenchidas | Não copiar collection/environment para este pacote. Omitidos intencionalmente; não usar senha no browser nem fixture como allowlist. |
| Upload expirado sem refresh, backend valida limite somente no submit | Orientar nova proposta; não inventar cancelamento nem limpeza automática. Reconciliar estado após mutação incerta. |
| Regra financeira fala dossiê completo; contrato V2 explicita decisão com cálculo persistido | Cálculo persistido e extração concluída habilitam decisão mesmo com Bedrock pendente/indisponível. |
| Gates antigos (Java/Python) não são metas frontend aprovadas | Preservar gates existentes; novos gates proporcionais definidos no plano e identificados como decisão do harness, não padrão universal. |

**Lacunas externas:** disponibilidade do endpoint, configuração exata do Cognito/CORS para a origem
efetiva, conta sintética e autorização para mutações de demo/custo precisam ser verificadas no
ambiente destino. Não são bloqueios para construir e validar localmente.

## Complemento V2 do harness (não alteração do handoff)
O handoff proíbe alterações de infraestrutura pelo agente frontend por default.
Esta entrega acrescenta preparação IaC/CI/CD e um caminho autorizado de deploy
frontend isolado, além de mudança restrita das allowlists em fonte de verdade do backend.
Nenhuma mutação ou custo é autorizado apenas pelo ZIP. Regras Java/Python, contratos
REST, estado e recursos do backend não são alterados pelo módulo.
