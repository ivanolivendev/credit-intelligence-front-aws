variable "name" {
  type = string
  description = "Prefixo exclusivo do frontend (não do backend)."
  validation {
    condition = can(regex("^[a-z0-9][a-z0-9-]{2,29}$", var.name))
    error_message = "Use 3–30 caracteres minúsculos, números e hífen."
  }
}
variable "bucket_name" {
  type = string
  description = "Nome globalmente exclusivo do bucket dedicado SOMENTE aos artefatos web."
}
variable "github_oidc_provider_arn" {
  type = string
  description = "ARN do provider OIDC GitHub JÁ gerenciado nesta conta."
}
variable "github_oidc_subject" {
  type = string
  description = "Claim sub EXATA verificada no repositório, incluindo refs/heads/main ou environment protegido."
  validation {
    condition = startswith(var.github_oidc_subject, "repo:") && !strcontains(var.github_oidc_subject, "*") && !strcontains(var.github_oidc_subject, "?")
    error_message = "Informe subject GitHub exato; wildcard proibido."
  }
}
variable "api_origin" {
  type = string
  description = "Origem HTTPS da API Java."
  validation {
    condition = can(regex("^https://[A-Za-z0-9.-]+(:[0-9]+)?$", var.api_origin))
    error_message = "Origem HTTPS sem caminho, query ou wildcard."
  }
}
variable "cognito_hosted_origin" {
  type = string
  validation {
    condition = can(regex("^https://[A-Za-z0-9.-]+$", var.cognito_hosted_origin))
    error_message = "Origem HTTPS Cognito exata."
  }
}
variable "cognito_issuer_origin" {
  type = string
  validation {
    condition = can(regex("^https://[A-Za-z0-9.-]+$", var.cognito_issuer_origin))
    error_message = "Origem HTTPS do issuer (sem path do pool)."
  }
}
variable "upload_origins" {
  type = set(string)
  description = "Origens HTTPS EXATAS dos endpoints S3 de upload do backend (não bucket estático)."
  validation {
    condition = length(var.upload_origins) > 0 && alltrue([for s in var.upload_origins : can(regex("^https://[A-Za-z0-9.-]+(:[0-9]+)?$", s))])
    error_message = "Descubra a origem presigned real; sem URLs assinadas ou wildcard."
  }
}
variable "tags" {
  type = map(string)
  default = {}
}
variable "price_class" {
  type = string
  description = "Escolha deliberada conforme público e orçamento; 100 ou 200 ou All."
  default = "PriceClass_100"
  validation {
    condition = contains(["PriceClass_100", "PriceClass_200", "PriceClass_All"], var.price_class)
    error_message = "Price class inválida."
  }
}
