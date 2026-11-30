# Módulo isolado. Não cria/edita Cognito, API Gateway, bucket de PDFs ou IAM do backend.
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
data "aws_partition" "current" {}

locals {
  tags = merge(var.tags, { Project = "Credit-Intelligence", Component = "frontend" })
  connect_sources = join(" ", sort(tolist(setunion(
    toset([var.api_origin, var.cognito_hosted_origin, var.cognito_issuer_origin]),
    var.upload_origins
  ))))
  origin_id = "frontend-s3"
}

resource "aws_s3_bucket" "site" {
  bucket = var.bucket_name
  force_destroy = false
  tags = local.tags
  lifecycle {
    prevent_destroy = true
  }
}
resource "aws_s3_bucket_public_access_block" "site" {
  bucket = aws_s3_bucket.site.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_ownership_controls" "site" {
  bucket = aws_s3_bucket.site.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}
resource "aws_s3_bucket_versioning" "site" {
  bucket = aws_s3_bucket.site.id
  versioning_configuration {
    status = "Enabled"
  }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "site" {
  bucket = aws_s3_bucket.site.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_cloudfront_origin_access_control" "site" {
  name = "${var.name}-oac"
  description = "Read-only CloudFront origin"
  origin_access_control_origin_type = "s3"
  signing_behavior = "always"
  signing_protocol = "sigv4"
}
resource "aws_cloudfront_function" "spa" {
  name = "${var.name}-spa-router"
  runtime = "cloudfront-js-2.0"
  publish = true
  code = file("${path.module}/spa.js")
  comment = "SPA routes only; no query logging"
}
resource "aws_cloudfront_cache_policy" "site" {
  name = "${var.name}-cache"
  min_ttl = 0
  default_ttl = 0
  max_ttl = 31536000
  parameters_in_cache_key_and_forwarded_to_origin {
    enable_accept_encoding_brotli = true
    enable_accept_encoding_gzip = true
    cookies_config {
      cookie_behavior = "none"
    }
    headers_config {
      header_behavior = "none"
    }
    query_strings_config {
      query_string_behavior = "none"
    }
  }
}
resource "aws_cloudfront_response_headers_policy" "site" {
  name = "${var.name}-security"
  security_headers_config {
    content_type_options {
      override = true
    }
    frame_options {
      frame_option = "DENY"
      override = true
    }
    referrer_policy {
      referrer_policy = "no-referrer"
      override = true
    }
    strict_transport_security {
      access_control_max_age_sec = 31536000
      include_subdomains = false
      preload = false
      override = true
    }
    content_security_policy {
      # Angular runtime component styles can be inline; NEVER allow unsafe-inline/eval in script-src.
      # Adapt CSP to verified browser behavior; local fonts/assets recommended.
      content_security_policy = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self' ${local.connect_sources}; form-action 'self' ${var.cognito_hosted_origin}; base-uri 'self'; frame-ancestors 'none'; object-src 'none'; manifest-src 'self'; worker-src 'none'"
      override = true
    }
  }
  custom_headers_config {
    items {
      header = "Permissions-Policy"
      value = "camera=(), microphone=(), geolocation=(), payment=()"
      override = true
    }
  }
}
resource "aws_cloudfront_distribution" "site" {
  enabled = true
  is_ipv6_enabled = true
  comment = "Credit Intelligence frontend"
  default_root_object = "index.html"
  price_class = var.price_class
  origin {
    domain_name = aws_s3_bucket.site.bucket_regional_domain_name
    origin_id = local.origin_id
    origin_path = "/site"
    origin_access_control_id = aws_cloudfront_origin_access_control.site.id
    s3_origin_config {
      origin_access_identity = ""
    }
  }
  default_cache_behavior {
    target_origin_id = local.origin_id
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods = ["GET", "HEAD"]
    cached_methods = ["GET", "HEAD"]
    compress = true
    cache_policy_id = aws_cloudfront_cache_policy.site.id
    response_headers_policy_id = aws_cloudfront_response_headers_policy.site.id
    function_association {
      event_type = "viewer-request"
      function_arn = aws_cloudfront_function.spa.arn
    }
  }
  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
  viewer_certificate {
    cloudfront_default_certificate = true
  }
  # No logs/query forwarding by default: OAuth callback has code/state.
  # No custom_error_response: missing JS/CSS must remain errors, not index.html.
  tags = local.tags
  lifecycle {
    prevent_destroy = true
  }
}
resource "aws_s3_bucket_policy" "site" {
  bucket = aws_s3_bucket.site.id
  depends_on = [aws_s3_bucket_public_access_block.site]
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid = "CloudFrontReadOnly"
        Effect = "Allow"
        Principal = { Service = "cloudfront.amazonaws.com" }
        Action = "s3:GetObject"
        Resource = "${aws_s3_bucket.site.arn}/site/*"
        Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.site.arn } }
      },
      {
        Sid = "DenyInsecureTransport"
        Effect = "Deny"
        Principal = "*"
        Action = "s3:*"
        Resource = [aws_s3_bucket.site.arn, "${aws_s3_bucket.site.arn}/*"]
        Condition = { Bool = { "aws:SecureTransport" = "false", "aws:PrincipalIsAWSService" = "false" } }
      }
    ]
  })
}

resource "aws_iam_role" "release" {
  name = "${var.name}-github-release"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = { Federated = var.github_oidc_provider_arn }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = { StringEquals = {
        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        "token.actions.githubusercontent.com:sub" = var.github_oidc_subject
      } }
    }]
  })
  max_session_duration = 3600
  tags = local.tags
}
resource "aws_iam_role_policy" "release" {
  name = "${var.name}-release"
  role = aws_iam_role.release.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["s3:GetBucketLocation", "s3:GetBucketVersioning", "s3:GetBucketPublicAccessBlock", "s3:ListBucket"]
        Resource = aws_s3_bucket.site.arn
      },
      {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject"]
        Resource = ["${aws_s3_bucket.site.arn}/site/index.html", "${aws_s3_bucket.site.arn}/site/releases/*", "${aws_s3_bucket.site.arn}/manifests/*"]
      },
      {
        Effect = "Allow"
        Action = ["cloudfront:GetDistribution", "cloudfront:CreateInvalidation", "cloudfront:GetInvalidation"]
        Resource = aws_cloudfront_distribution.site.arn
      }
    ]
  })
}
