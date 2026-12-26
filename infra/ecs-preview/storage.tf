resource "aws_efs_file_system" "postgres" {
  encrypted       = true
  throughput_mode = "bursting"

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_efs_mount_target" "postgres" {
  file_system_id  = aws_efs_file_system.postgres.id
  subnet_id       = aws_subnet.preview.id
  security_groups = [aws_security_group.efs.id]
}

resource "aws_efs_access_point" "postgres" {
  file_system_id = aws_efs_file_system.postgres.id

  posix_user {
    uid = 999
    gid = 999
  }

  root_directory {
    path = "/postgres"

    creation_info {
      owner_uid   = 999
      owner_gid   = 999
      permissions = "0700"
    }
  }
}

resource "aws_s3_bucket" "assets" {
  bucket_prefix = "security-lab-preview-"

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_public_access_block" "assets" {
  bucket                  = aws_s3_bucket.assets.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_policy" "assets" {
  bucket = aws_s3_bucket.assets.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.assets.arn, "${aws_s3_bucket.assets.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}
