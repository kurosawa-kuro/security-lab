terraform {
  required_version = "~> 1.12"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ap-northeast-1"
}

resource "aws_ecr_repository" "preview" {
  for_each             = toset(["api", "web", "postgres"])
  name                 = "security-lab-preview/${each.key}"
  image_tag_mutability = "IMMUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = { Project = "security-lab", Environment = "http-preview" }
}

output "repositories" {
  value = { for name, repository in aws_ecr_repository.preview : name => {
    arn = repository.arn
    url = repository.repository_url
  } }
}
