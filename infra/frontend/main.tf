terraform {
  required_version = ">= 1.10.0"
  backend "s3" {
    bucket       = "credit-intelligence-526808519005-us-east-2-tfstate"
    key          = "frontend/demo/terraform.tfstate"
    region       = "us-east-2"
    encrypt      = true
    use_lockfile = true
  }
  required_providers {
    aws = { source = "hashicorp/aws", version = ">= 5.0, < 7.0" }
  }
}
provider "aws" { region = var.region }
variable "region" { type = string }
variable "bucket_name" { type = string }
variable "github_oidc_provider_arn" { type = string }
variable "github_oidc_subject" { type = string }
variable "api_origin" { type = string }
variable "cognito_hosted_origin" { type = string }
variable "cognito_issuer_origin" { type = string }
variable "upload_origins" { type = set(string) }
module "frontend" {
  source                   = "../../credit-intelligence-frontend-harness/cloud/terraform/modules/frontend"
  name                     = "credit-intelligence-frontend"
  bucket_name              = var.bucket_name
  github_oidc_provider_arn = var.github_oidc_provider_arn
  github_oidc_subject      = var.github_oidc_subject
  api_origin               = var.api_origin
  cognito_hosted_origin    = var.cognito_hosted_origin
  cognito_issuer_origin    = var.cognito_issuer_origin
  upload_origins           = var.upload_origins
  price_class              = "PriceClass_200"
  tags                     = { Environment = "demo", ManagedBy = "Terraform" }
}
output "frontend_origin" { value = module.frontend.origin }
output "release_role_arn" { value = module.frontend.release_role_arn }
output "release_target" { value = module.frontend.release_target }
