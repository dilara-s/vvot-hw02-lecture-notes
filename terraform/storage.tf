locals {
  bucket_name = "${var.prefix}-notes-${substr(sha256(var.folder_id), 0, 10)}"
  bucket_arn  = "arn:aws:s3:::${local.bucket_name}"
}

resource "yandex_storage_bucket" "notes" {
  bucket        = local.bucket_name
  folder_id     = var.folder_id
  force_destroy = true

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  lifecycle {
    ignore_changes = [policy]
  }
}

variable "deployer_id" {
  type = string
}

resource "yandex_storage_bucket_policy" "notes" {
  bucket = yandex_storage_bucket.notes.bucket
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = var.deployer_id }
        Action    = "s3:*"
        Resource  = local.bucket_arn
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.web.id }
        Action    = "s3:GetObject"
        Resource  = "${local.bucket_arn}/notes/*"
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.worker.id }
        Action    = ["s3:GetObject", "s3:PutObject"]
        Resource  = ["${local.bucket_arn}/temp/*", "${local.bucket_arn}/notes/*"]
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.worker.id }
        Action    = "s3:DeleteObject"
        Resource  = "${local.bucket_arn}/temp/*"
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.worker.id }
        Action    = "s3:ListBucket"
        Resource  = local.bucket_arn
        Condition = { StringLike = { "s3:prefix" = "temp/*" } }
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.scheduler.id }
        Action    = "s3:DeleteObject"
        Resource  = "${local.bucket_arn}/temp/*"
      },
      {
        Effect    = "Allow"
        Principal = { CanonicalUser = yandex_iam_service_account.scheduler.id }
        Action    = "s3:ListBucket"
        Resource  = local.bucket_arn
        Condition = { StringLike = { "s3:prefix" = "temp/*" } }
      }
    ]
  })
}
