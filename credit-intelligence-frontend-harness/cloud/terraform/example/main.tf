# EXAMPLE ROOT ONLY. Copy/adapt into the destination infra layout.
# Choose a dedicated existing, encrypted/locked remote state before any apply.
# Do NOT use the backend stack's state key. Do NOT commit state or plan binaries.
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source = "hashicorp/aws"
      version = ">= 5.0, < 7.0"
    }
  }
}
variable "region" { type = string }
variable "name" { type = string }
variable "bucket_name" { type = string }
variable "github_oidc_provider_arn" { type = string }
variable "github_oidc_subject" { type = string }
variable "api_origin" { type = string }
variable "cognito_hosted_origin" { type = string }
variable "cognito_issuer_origin" { type = string }
variable "upload_origins" { type = set(string) }
provider "aws" {
  region = var.region
}
module "frontend" {
  source = "../modules/frontend"
  name = var.name
  bucket_name = var.bucket_name
  github_oidc_provider_arn = var.github_oidc_provider_arn
  github_oidc_subject = var.github_oidc_subject
  api_origin = var.api_origin
  cognito_hosted_origin = var.cognito_hosted_origin
  cognito_issuer_origin = var.cognito_issuer_origin
  upload_origins = var.upload_origins
}
output "frontend_origin" { value = module.frontend.origin }
output "release_role_arn" { value = module.frontend.release_role_arn }
output "release_target" { value = module.frontend.release_target }
