locals {
  prefix = "${var.project_name}-${var.environment}"
}

# ============================================================
# S3 — Data bucket (Discogs CSV)
# ============================================================

resource "aws_s3_bucket" "data" {
  bucket_prefix = "${local.prefix}-data-"
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "data" {
  bucket = aws_s3_bucket.data.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Upload the CSV
resource "aws_s3_object" "discogs_csv" {
  bucket = aws_s3_bucket.data.id
  key    = var.discogs_csv_key
  source = "${path.module}/../data/discogs.csv"
  etag   = filemd5("${path.module}/../data/discogs.csv")
}

# ============================================================
# S3 — Frontend bucket (static site)
# ============================================================

resource "aws_s3_bucket" "frontend" {
  bucket_prefix = "${local.prefix}-web-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ============================================================
# CloudFront — Origin Access Control + Distribution
# ============================================================

resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "${local.prefix}-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  default_root_object = "index.html"
  price_class         = "PriceClass_100"
  comment             = "Luke's Record Collection frontend"

  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = "s3-frontend"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }

  default_cache_behavior {
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "s3-frontend"
    viewer_protocol_policy = "redirect-to-https"
    compress               = true

    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }

    min_ttl     = 0
    default_ttl = 3600
    max_ttl     = 86400
  }

  # SPA: route 404s to index.html
  custom_error_response {
    error_code         = 403
    response_code      = 200
    response_page_path = "/index.html"
  }

  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

# S3 bucket policy for CloudFront OAC
resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowCloudFrontServicePrincipal"
        Effect    = "Allow"
        Principal = { Service = "cloudfront.amazonaws.com" }
        Action    = "s3:GetObject"
        Resource  = "${aws_s3_bucket.frontend.arn}/*"
        Condition = {
          StringEquals = {
            "AWS:SourceArn" = aws_cloudfront_distribution.frontend.arn
          }
        }
      }
    ]
  })
}

# ============================================================
# Lambda — Backend
# ============================================================

# Build the Lambda package
resource "null_resource" "lambda_build" {
  triggers = {
    backend_hash = sha256(join("", [
      filesha256("${path.module}/../backend/handler.py"),
      filesha256("${path.module}/../backend/data_loader.py"),
      filesha256("${path.module}/../backend/mcp_server.py"),
      filesha256("${path.module}/../backend/orchestrator.py"),
      filesha256("${path.module}/../backend/requirements.txt"),
    ]))
  }

  provisioner "local-exec" {
    working_dir = path.module
    command     = <<-EOT
      rm -rf /tmp/lambda-build /tmp/lambda.zip
      mkdir -p /tmp/lambda-build
      pip install -r ../backend/requirements.txt -t /tmp/lambda-build --quiet
      cp ../backend/handler.py /tmp/lambda-build/
      cp ../backend/data_loader.py /tmp/lambda-build/
      cp ../backend/mcp_server.py /tmp/lambda-build/
      cp ../backend/orchestrator.py /tmp/lambda-build/
      cd /tmp/lambda-build && zip -r /tmp/lambda.zip . -x '__pycache__/*' '*.pyc'
    EOT
  }
}

data "local_file" "lambda_zip" {
  filename   = "/tmp/lambda.zip"
  depends_on = [null_resource.lambda_build]
}

resource "aws_lambda_function" "api" {
  function_name    = "${local.prefix}-api"
  filename         = "/tmp/lambda.zip"
  source_code_hash = data.local_file.lambda_zip.content_base64sha256
  handler          = "handler.lambda_handler"
  runtime          = "python3.11"
  timeout          = 60
  memory_size      = 512

  role = aws_iam_role.lambda.arn

  environment {
    variables = {
      DISCOGS_BUCKET   = aws_s3_bucket.data.id
      DISCOGS_KEY      = var.discogs_csv_key
      BEDROCK_MODEL_ID = var.bedrock_model_id
      BEDROCK_REGION   = var.bedrock_region
    }
  }

  depends_on = [
    null_resource.lambda_build,
    aws_iam_role_policy_attachment.lambda_basic,
  ]
}

# ============================================================
# IAM — Lambda execution role
# ============================================================

resource "aws_iam_role" "lambda" {
  name = "${local.prefix}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action    = "sts:AssumeRole"
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# S3 read access for data bucket
resource "aws_iam_role_policy" "lambda_s3" {
  name = "${local.prefix}-lambda-s3"
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "${aws_s3_bucket.data.arn}/${var.discogs_csv_key}"
      }
    ]
  })
}

# Bedrock invoke access — scoped to Nova Lite
resource "aws_iam_role_policy" "lambda_bedrock" {
  name = "${local.prefix}-lambda-bedrock"
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]
        Resource = [
          "arn:aws:bedrock:${var.bedrock_region}::foundation-model/${var.bedrock_model_id}"
        ]
      }
    ]
  })
}

# ============================================================
# API Gateway (HTTP API v2)
# ============================================================

resource "aws_apigatewayv2_api" "api" {
  name          = "${local.prefix}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST", "OPTIONS"]
    allow_headers = ["Content-Type"]
    max_age       = 3600
  }
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_logs.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      ip             = "$context.identity.sourceIp"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      routeKey       = "$context.routeKey"
      status         = "$context.status"
      protocol       = "$context.protocol"
      responseLength = "$context.responseLength"
      integrationError = "$context.integrationErrorMessage"
    })
  }
}

resource "aws_cloudwatch_log_group" "api_logs" {
  name              = "/aws/apigateway/${local.prefix}"
  retention_in_days = 7
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
}

# Routes
resource "aws_apigatewayv2_route" "chat" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "POST /chat"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "health" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "GET /health"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "tools" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "GET /tools"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# Lambda permission for API Gateway
resource "aws_lambda_permission" "apigw" {
  statement_id  = "AllowAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*"
}

# ============================================================
# Frontend deployment — build + upload to S3
# ============================================================

# Generate config.js with the API URL
resource "local_file" "frontend_config" {
  filename = "${path.module}/../frontend/dist/config.js"
  content  = <<-EOT
    window.__CONFIG__ = {
      API_BASE_URL: "${aws_apigatewayv2_api.api.api_endpoint}"
    };
  EOT

  depends_on = [null_resource.frontend_build]
}

resource "null_resource" "frontend_build" {
  triggers = {
    always_run = timestamp()
  }

  provisioner "local-exec" {
    working_dir = "${path.module}/../frontend"
    command     = "npm run build"
  }
}

# Upload frontend files to S3
resource "null_resource" "frontend_deploy" {
  triggers = {
    always_run = timestamp()
  }

  provisioner "local-exec" {
    command = <<-EOT
      aws s3 sync ${path.module}/../frontend/dist/ s3://${aws_s3_bucket.frontend.id}/ \
        --delete \
        --cache-control "public, max-age=3600"
    EOT
  }

  depends_on = [
    null_resource.frontend_build,
    local_file.frontend_config,
  ]
}
