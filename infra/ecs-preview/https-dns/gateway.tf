data "aws_vpc" "preview" {
  tags = { Project = "security-lab", Environment = "http-preview" }
}

data "aws_subnet" "preview" {
  vpc_id = data.aws_vpc.preview.id
  tags   = { Project = "security-lab", Environment = "http-preview" }
}

data "aws_security_group" "task" {
  vpc_id = data.aws_vpc.preview.id
  filter {
    name   = "group-name"
    values = ["security-lab-preview-task-*"]
  }
}

resource "aws_security_group" "gateway" {
  name_prefix = "security-lab-gateway-"
  description = "API Gateway VPC link for the application web container"
  vpc_id      = data.aws_vpc.preview.id
}

resource "aws_vpc_security_group_egress_rule" "gateway_to_web" {
  security_group_id            = aws_security_group.gateway.id
  referenced_security_group_id = data.aws_security_group.task.id
  ip_protocol                  = "tcp"
  from_port                    = 3000
  to_port                      = 3000
}

resource "aws_vpc_security_group_ingress_rule" "web_from_gateway" {
  security_group_id            = data.aws_security_group.task.id
  referenced_security_group_id = aws_security_group.gateway.id
  ip_protocol                  = "tcp"
  from_port                    = 3000
  to_port                      = 3000
}

resource "aws_service_discovery_private_dns_namespace" "application" {
  name = "services.security-lab.internal"
  vpc  = data.aws_vpc.preview.id
}

resource "aws_service_discovery_service" "web" {
  name = "web"

  dns_config {
    namespace_id   = aws_service_discovery_private_dns_namespace.application.id
    routing_policy = "MULTIVALUE"

    dns_records {
      ttl  = 15
      type = "SRV"
    }
  }
}

resource "aws_apigatewayv2_vpc_link" "application" {
  name               = "security-lab"
  subnet_ids         = [data.aws_subnet.preview.id]
  security_group_ids = [aws_security_group.gateway.id]
}

resource "aws_apigatewayv2_api" "application" {
  name                         = "security-lab"
  protocol_type                = "HTTP"
  disable_execute_api_endpoint = true
}

resource "aws_apigatewayv2_integration" "web" {
  api_id                 = aws_apigatewayv2_api.application.id
  integration_type       = "HTTP_PROXY"
  integration_method     = "ANY"
  integration_uri        = aws_service_discovery_service.web.arn
  connection_type        = "VPC_LINK"
  connection_id          = aws_apigatewayv2_vpc_link.application.id
  payload_format_version = "1.0"
  request_parameters     = { "overwrite:path" = "$request.path" }
}

resource "aws_apigatewayv2_route" "web" {
  api_id    = aws_apigatewayv2_api.application.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.web.id}"
}

resource "aws_apigatewayv2_stage" "application" {
  api_id      = aws_apigatewayv2_api.application.id
  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_burst_limit = 8
    throttling_rate_limit  = 2
  }
}
