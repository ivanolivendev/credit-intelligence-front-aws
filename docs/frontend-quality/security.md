# Segurança
Bearer é limitado à origem exata configurada da API; URL S3 não recebe bearer. Correlation ID é UUID aleatório. Não há fluxo de senha, segredo, localStorage de token, HTML de explicação ou POST legado. Scan local procura marcadores AWS, fluxo de senha, persistência de token e logs sensíveis. Integração OAuth/PKCE real requer configuração autorizada do ambiente.
