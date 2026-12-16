terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

variable "env" { type = string, default = "dev" }

resource "aws_kinesis_stream" "events" {
  name             = "usage-events-${var.env}"
  shard_count      = 2
  retention_period = 72
  stream_mode_details { stream_mode = "PROVISIONED" }
}

resource "aws_s3_bucket" "raw"        { bucket = "usage-raw-${var.env}" }
resource "aws_s3_bucket" "quarantine" { bucket = "usage-quarantine-${var.env}" }
resource "aws_sqs_queue" "dlq"        { name   = "usage-consumer-dlq-${var.env}" }

resource "aws_lambda_function" "consumer" {
  function_name = "usage-consumer-${var.env}"
  runtime       = "python3.12"
  handler       = "consumer.handler"
  filename      = "consumer.zip"
  role          = aws_iam_role.consumer.arn
  timeout       = 120
  dead_letter_config { target_arn = aws_sqs_queue.dlq.arn }
  environment {
    variables = {
      RAW_BUCKET        = aws_s3_bucket.raw.id
      QUARANTINE_BUCKET = aws_s3_bucket.quarantine.id
    }
  }
}

resource "aws_lambda_event_source_mapping" "kinesis" {
  event_source_arn  = aws_kinesis_stream.events.arn
  function_name     = aws_lambda_function.consumer.arn
  starting_position = "LATEST"
  batch_size        = 100
  maximum_retry_attempts = 3
  bisect_batch_on_function_error = true
}

resource "aws_iam_role" "consumer" {
  name = "usage-consumer-${var.env}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action = "sts:AssumeRole"
    }]
  })
}
# Attach scoped policies: kinesis:GetRecords on the stream,
# s3:PutObject on raw/quarantine buckets only, sqs:SendMessage on the DLQ.
