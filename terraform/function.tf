data "archive_file" "web" {
  type        = "zip"
  output_path = "${path.module}/.terraform/web.zip"

  dynamic "source" {
    for_each = toset(["index.py", "app.py", "services.py", "index.html", "requirements.txt"])
    content {
      filename = source.value
      content  = file("${path.module}/../web/${source.value}")
    }
  }
}

resource "yandex_function" "web" {
  name               = "${var.prefix}-web"
  folder_id          = var.folder_id
  runtime            = "python312"
  entrypoint         = "index.handler"
  memory             = 512
  execution_timeout  = "30"
  service_account_id = yandex_iam_service_account.web.id
  user_hash          = data.archive_file.web.output_base64sha256

  content {
    zip_filename = data.archive_file.web.output_path
  }

  environment = {
    YDB_ENDPOINT = trimsuffix(split("?", yandex_ydb_database_serverless.notes.ydb_full_endpoint)[0], "/")
    YDB_DATABASE = yandex_ydb_database_serverless.notes.database_path
    YDB_TABLE    = yandex_ydb_table.jobs.path
    QUEUE_URL    = yandex_message_queue.jobs.id
    BUCKET_NAME  = yandex_storage_bucket.notes.bucket
  }

  secrets {
    id                   = yandex_lockbox_secret.web.id
    version_id           = yandex_lockbox_secret_version_hashed.web.id
    key                  = "access"
    environment_variable = "APP_ACCESS_KEY_ID"
  }

  secrets {
    id                   = yandex_lockbox_secret.web.id
    version_id           = yandex_lockbox_secret_version_hashed.web.id
    key                  = "secret"
    environment_variable = "APP_SECRET_ACCESS_KEY"
  }

  depends_on = [
    yandex_lockbox_secret_iam_binding.web,
    yandex_ydb_database_iam_member.writers,
    yandex_resourcemanager_folder_iam_member.queue_writers
  ]
}
