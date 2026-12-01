data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-x86_64"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_security_group" "kmeans_compute" {
  name        = "${var.project_name}-${var.environment}-compute-sg"
  description = "Security group for K-means pipeline EC2 instance"

  egress {
    description = "Allow outbound traffic to S3 and package repositories"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

resource "aws_instance" "kmeans_worker" {
  ami                    = data.aws_ami.al2023.id
  instance_type          = "t3.micro" 
  iam_instance_profile   = aws_iam_instance_profile.kmeans_pipeline.name
  vpc_security_group_ids = [aws_security_group.kmeans_compute.id]

  tags = {
    Name        = "${var.project_name}-${var.environment}-worker"
    Project     = var.project_name
    Environment = var.environment
  }
}

output "kmeans_instance_id" {
  description = "EC2 instance ID running the K-means worker"
  value       = aws_instance.kmeans_worker.id
}

output "kmeans_instance_public_ip" {
  description = "Public IP address of the K-means worker instance"
  value       = aws_instance.kmeans_worker.public_ip
}