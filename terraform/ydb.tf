resource "yandex_ydb_database_serverless" "notes" {
  name                = "${var.prefix}-ydb"
  folder_id           = var.folder_id
  deletion_protection = false
}

resource "yandex_ydb_table" "jobs" {
  path              = "${var.prefix}-jobs"
  connection_string = yandex_ydb_database_serverless.notes.ydb_full_endpoint
  primary_key       = ["id"]

  column {
    name     = "id"
    type     = "Utf8"
    not_null = true
  }

  dynamic "column" {
    for_each = {
      title         = "Utf8"
      video_url     = "Utf8"
      created_at    = "Timestamp"
      updated_at    = "Timestamp"
      status        = "Utf8"
      stage         = "Utf8"
      operation_id  = "Utf8"
      pdf_key       = "Utf8"
      error_message = "Utf8"
      attempts      = "Uint32"
      locked_until  = "Timestamp"
    }

    content {
      name = column.key
      type = column.value
    }
  }
}

resource "yandex_ydb_database_iam_member" "writers" {
  for_each = {
    web    = yandex_iam_service_account.web.id
    worker = yandex_iam_service_account.worker.id
  }

  database_id = yandex_ydb_database_serverless.notes.id
  role        = "ydb.editor"
  member      = "serviceAccount:${each.value}"
}

resource "yandex_ydb_database_iam_member" "scheduler" {
  database_id = yandex_ydb_database_serverless.notes.id
  role        = "ydb.viewer"
  member      = "serviceAccount:${yandex_iam_service_account.scheduler.id}"
}
