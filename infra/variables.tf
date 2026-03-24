variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (e.g., dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "lukes-records"
}

variable "bedrock_model_id" {
  description = "Bedrock model ID for Nova Lite"
  type        = string
  default     = "amazon.nova-lite-v1:0"
}

variable "bedrock_region" {
  description = "AWS region for Bedrock (may differ from deployment region)"
  type        = string
  default     = "us-east-1"
}

variable "discogs_csv_key" {
  description = "S3 key for the Discogs CSV file"
  type        = string
  default     = "discogs.csv"
}
