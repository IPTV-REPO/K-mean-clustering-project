data "aws_iam_policy_document" "kmeans_s3_access" {
  # Read & list raw input images only
  statement {
    sid    = "ReadInputBucket"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:ListBucket",
    ]
    resources = [
      aws_s3_bucket.input_images.arn,
      "${aws_s3_bucket.input_images.arn}/*",
    ]
  }

  # Read, list, and write compressed output images
  statement {
    sid    = "WriteOutputBucket"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:ListBucket",
    ]
    resources = [
      aws_s3_bucket.output_images.arn,
      "${aws_s3_bucket.output_images.arn}/*",
    ]
  }
}

resource "aws_iam_policy" "kmeans_s3_access" {
  name        = "${var.project_name}-${var.environment}-s3-access"
  description = "Least-privilege S3 access for K-means input and output buckets"
  policy      = data.aws_iam_policy_document.kmeans_s3_access.json

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

data "aws_iam_policy_document" "kmeans_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "kmeans_pipeline" {
  name               = "${var.project_name}-${var.environment}-pipeline-role"
  assume_role_policy = data.aws_iam_policy_document.kmeans_assume_role.json

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

resource "aws_iam_role_policy_attachment" "kmeans_s3_access" {
  role       = aws_iam_role.kmeans_pipeline.name
  policy_arn = aws_iam_policy.kmeans_s3_access.arn
}

resource "aws_iam_instance_profile" "kmeans_pipeline" {
  name = "${var.project_name}-${var.environment}-pipeline-profile"
  role = aws_iam_role.kmeans_pipeline.name

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}