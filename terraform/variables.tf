variable "aws_region" {
  description = "AWS region where infrastructure is deployed"
  type        = string
  default     = "eu-west-3"
}

variable "project_name" {
  description = "Name prefix used for project resources"
  type        = string
  default     = "kmeans-mlops"
}

variable "environment" {
  description = "Deployment environment name (e.g., dev, staging, prod)"
  type        = string
  default     = "dev"
}