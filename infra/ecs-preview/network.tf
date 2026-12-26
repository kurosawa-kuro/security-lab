resource "aws_vpc" "preview" {
  cidr_block           = "10.91.0.0/24"
  enable_dns_support   = true
  enable_dns_hostnames = true
}

resource "aws_internet_gateway" "preview" {
  vpc_id = aws_vpc.preview.id
}

resource "aws_subnet" "preview" {
  vpc_id     = aws_vpc.preview.id
  cidr_block = "10.91.0.0/26"
}

resource "aws_route_table" "preview" {
  vpc_id = aws_vpc.preview.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.preview.id
  }
}

resource "aws_route_table_association" "preview" {
  subnet_id      = aws_subnet.preview.id
  route_table_id = aws_route_table.preview.id
}

resource "aws_security_group" "task" {
  name_prefix = "security-lab-preview-task-"
  description = "ECS preview accessed through Session Manager"
  vpc_id      = aws_vpc.preview.id
}

resource "aws_security_group" "efs" {
  name_prefix = "security-lab-preview-efs-"
  description = "NFS from ECS preview"
  vpc_id      = aws_vpc.preview.id
}

resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.task.id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "nfs" {
  security_group_id            = aws_security_group.task.id
  referenced_security_group_id = aws_security_group.efs.id
  from_port                    = 2049
  to_port                      = 2049
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "nfs" {
  security_group_id            = aws_security_group.efs.id
  referenced_security_group_id = aws_security_group.task.id
  from_port                    = 2049
  to_port                      = 2049
  ip_protocol                  = "tcp"
}
