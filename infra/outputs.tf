output "cloudfront_url" {
  description = "URL for the frontend web app"
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
}

output "api_url" {
  description = "URL for the backend API"
  value       = aws_apigatewayv2_api.api.api_endpoint
}

output "data_bucket" {
  description = "S3 bucket containing the Discogs CSV"
  value       = aws_s3_bucket.data.id
}

output "frontend_bucket" {
  description = "S3 bucket containing the frontend build"
  value       = aws_s3_bucket.frontend.id
}

output "lambda_function" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.api.function_name
}

output "lambda_log_group" {
  description = "CloudWatch log group for Lambda"
  value       = "/aws/lambda/${aws_lambda_function.api.function_name}"
}
