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
  default_tags {
    tags = { Project = "security-lab", Environment = "http-preview" }
  }
}

variable "release_sha" {
  type = string
  validation {
    condition     = can(regex("^[0-9a-f]{40}$", var.release_sha))
    error_message = "Use the full main commit SHA."
  }
}

variable "images" {
  type = object({ api = string, web = string, postgres = string })
  validation {
    condition     = alltrue([for image in values(var.images) : can(regex("@sha256:[0-9a-f]{64}$", image))])
    error_message = "Images must use immutable digests."
  }
}

variable "ecr_repository_arns" {
  type = set(string)
}

variable "secret_parameter_arns" {
  type = object({ DB_OWNER_PASSWORD = string, APP_DB_PASSWORD = string, AUTH_DB_PASSWORD = string, PREVIEW_USERS = string })
}

data "aws_ecs_cluster" "default" {
  cluster_name = "default"
}

resource "aws_cloudwatch_log_group" "preview" {
  name              = "/ecs/security-lab-http-preview"
  retention_in_days = 7
}

locals {
  database_environment = [
    { name = "DB_HOST", value = "127.0.0.1" },
    { name = "S3_BUCKET", value = aws_s3_bucket.assets.bucket },
    { name = "AWS_DEFAULT_REGION", value = "ap-northeast-1" }
  ]
  secret_refs = { for name, arn in var.secret_parameter_arns : name => { name = name, valueFrom = arn } }
  log_config = {
    logDriver = "awslogs"
    options = {
      awslogs-group         = aws_cloudwatch_log_group.preview.name
      awslogs-region        = "ap-northeast-1"
      awslogs-stream-prefix = "preview"
    }
  }
}

resource "aws_ecs_task_definition" "preview" {
  family                   = "security-lab-http-preview"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  tags                     = { ReleaseSHA = var.release_sha }

  volume {
    name = "postgres"
    efs_volume_configuration {
      file_system_id     = aws_efs_file_system.postgres.id
      transit_encryption = "ENABLED"
      authorization_config {
        access_point_id = aws_efs_access_point.postgres.id
        iam             = "ENABLED"
      }
    }
  }

  container_definitions = jsonencode([
    {
      name       = "lifetime", image = var.images.postgres, essential = true
      entryPoint = ["/bin/sh", "-ec"], command = ["sleep 86400"]
      user       = "999:999", logConfiguration = local.log_config
    },
    {
      name        = "db", image = var.images.postgres, essential = true
      entryPoint  = ["/usr/bin/flock", "--nonblock", "--no-fork", "/var/lib/postgresql/data/ecs-postgres.lock", "/usr/local/bin/docker-entrypoint.sh"]
      command     = ["postgres"]
      user        = "999:999", logConfiguration = local.log_config
      environment = [{ name = "PGDATA", value = "/var/lib/postgresql/data/pgdata" }]
      secrets     = [{ name = "POSTGRES_PASSWORD", valueFrom = var.secret_parameter_arns.DB_OWNER_PASSWORD }]
      mountPoints = [{ sourceVolume = "postgres", containerPath = "/var/lib/postgresql/data" }]
      healthCheck = { command = ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U postgres"], interval = 5, timeout = 3, retries = 12, startPeriod = 30 }
    },
    {
      name        = "init", image = var.images.api, essential = false
      command     = ["python", "bootstrap.py"], logConfiguration = local.log_config
      environment = local.database_environment
      secrets     = values(local.secret_refs)
      dependsOn   = [{ containerName = "db", condition = "HEALTHY" }]
    },
    {
      name = "api", image = var.images.api, essential = true
      environment = concat(local.database_environment, [
        { name = "PUBLIC_ORIGIN", value = "http://localhost:3317" },
        { name = "RELEASE_SHA", value = var.release_sha }
      ])
      secrets          = [local.secret_refs.APP_DB_PASSWORD, local.secret_refs.AUTH_DB_PASSWORD]
      logConfiguration = local.log_config
      dependsOn        = [{ containerName = "init", condition = "SUCCESS" }]
      healthCheck = {
        command     = ["CMD", "python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health', timeout=3).close()"]
        interval    = 15
        timeout     = 5
        retries     = 5
        startPeriod = 15
      }
    },
    {
      name             = "web", image = var.images.web, essential = true
      logConfiguration = local.log_config
      dependsOn        = [{ containerName = "api", condition = "HEALTHY" }]
    }
  ])

  depends_on = [aws_efs_mount_target.postgres, aws_iam_role_policy.execution, aws_iam_role_policy.task]
}

output "preview" {
  value = {
    cluster         = data.aws_ecs_cluster.default.arn
    task_definition = aws_ecs_task_definition.preview.arn
    subnet          = aws_subnet.preview.id
    security_group  = aws_security_group.task.id
    sha             = var.release_sha
  }
}
