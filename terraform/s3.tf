data "aws_caller_identity" "current" {}

locals {
  account_id = data.aws_caller_identity.current.account_id
  bucket_names = {
    input  = "kmeans-raw-input-${local.account_id}"
    output = "kmeans-compressed-output-${local.account_id}"
  }
}

resource "aws_s3_bucket" "input_images" {
  bucket = local.bucket_names.input

  tags = {
    Project     = var.project_name
    Environment = var.environment
    Stage       = "input"
  }
}

resource "aws_s3_bucket_public_access_block" "input_images" {
  bucket = aws_s3_bucket.input_images.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "input_images" {
  bucket = aws_s3_bucket.input_images.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket" "output_images" {
  bucket = local.bucket_names.output

  tags = {
    Project     = var.project_name
    Environment = var.environment
    Stage       = "output"
  }
}

resource "aws_s3_bucket_public_access_block" "output_images" {
  bucket = aws_s3_bucket.output_images.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "output_images" {
  bucket = aws_s3_bucket.output_images.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}