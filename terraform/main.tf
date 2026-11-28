terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-2"
}

resource "aws_vpc" "tecnosoluciones_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  tags = {
    Name = "tecnosoluciones-vpc"
  }
}

resource "aws_s3_bucket" "assets_bucket" {
  bucket = "tecnosoluciones-global-nissi-2026"
}

resource "aws_security_group" "web_sg" {
  name        = "web-tecnosoluciones"
  description = "Trafico HTTP/HTTPS y puerto 5000"
  vpc_id      = aws_vpc.tecnosoluciones_vpc.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 5000
    to_port     = 5000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}