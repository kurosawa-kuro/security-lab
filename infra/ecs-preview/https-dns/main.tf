terraform {
  required_version = "~> 1.12"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

provider "aws" {
  region              = "ap-northeast-1"
  allowed_account_ids = ["889082311746"]

  default_tags {
    tags = { Project = "security-lab", Environment = "https-public" }
  }
}

data "aws_route53_zone" "public" {
  name         = "tk-k8s.com."
  private_zone = false
}

resource "aws_acm_certificate" "public" {
  domain_name       = "security-lab.tk-k8s.com"
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_route53_record" "certificate_validation" {
  for_each = {
    for option in aws_acm_certificate.public.domain_validation_options :
    option.domain_name => option
  }

  zone_id         = data.aws_route53_zone.public.zone_id
  name            = each.value.resource_record_name
  type            = each.value.resource_record_type
  records         = [each.value.resource_record_value]
  ttl             = 300
  allow_overwrite = false
}

resource "aws_acm_certificate_validation" "public" {
  certificate_arn = aws_acm_certificate.public.arn
  validation_record_fqdns = [
    for record in aws_route53_record.certificate_validation : record.fqdn
  ]
}

resource "aws_apigatewayv2_domain_name" "public" {
  domain_name = aws_acm_certificate.public.domain_name

  domain_name_configuration {
    certificate_arn = aws_acm_certificate_validation.public.certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }
}

resource "aws_route53_record" "public" {
  zone_id         = data.aws_route53_zone.public.zone_id
  name            = aws_apigatewayv2_domain_name.public.domain_name
  type            = "A"
  allow_overwrite = false

  alias {
    name                   = aws_apigatewayv2_domain_name.public.domain_name_configuration[0].target_domain_name
    zone_id                = aws_apigatewayv2_domain_name.public.domain_name_configuration[0].hosted_zone_id
    evaluate_target_health = false
  }
}

output "public_url" {
  value = "https://${aws_apigatewayv2_domain_name.public.domain_name}"
}
