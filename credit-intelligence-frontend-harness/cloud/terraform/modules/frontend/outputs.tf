output "origin" {
  value = "https://${aws_cloudfront_distribution.site.domain_name}"
}
output "release_role_arn" {
  value = aws_iam_role.release.arn
}
output "release_target" {
  value = {
    account_id = data.aws_caller_identity.current.account_id
    region = data.aws_region.current.name
    bucket = aws_s3_bucket.site.id
    distribution_id = aws_cloudfront_distribution.site.id
    origin = "https://${aws_cloudfront_distribution.site.domain_name}"
    bucket_regional_domain = aws_s3_bucket.site.bucket_regional_domain_name
  }
}
