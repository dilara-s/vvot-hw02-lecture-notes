data "archive_file" "scheduler" {
  type        = "zip"
  output_path = "${path.module}/.terraform/scheduler.zip"

  dynamic "source" {
    for_each = toset(["scheduler.py", "services.py", "requirements.txt"])
    content {
      filename = source.value
      content  = file("${path.module}/../web/${source.value}")
    }
  }
}

resource "yandex_function" "scheduler" {
  name               = "${var.prefix}-scheduler"
  folder_id          = var.folder_id
  runtime            = "python312"
  entrypoint         = "scheduler.handler"
  memory             = 512
  execution_timeout  = "30"
  service_account_id = yandex_iam_service_account.scheduler.id
  user_hash          = data.archive_file.scheduler.output_base64sha256

  content {
    zip_filename = data.archive_file.scheduler.output_path
  }

  environment = {
    YDB_ENDPOINT = trimsuffix(split("?", yandex_ydb_database_serverless.notes.ydb_full_endpoint)[0], "/")
    YDB_DATABASE = yandex_ydb_database_serverless.notes.database_path
    YDB_TABLE    = yandex_ydb_table.jobs.path
    QUEUE_URL    = yandex_message_queue.jobs.id
    BUCKET_NAME  = yandex_storage_bucket.notes.bucket
  }

  secrets {
    id                   = yandex_lockbox_secret.scheduler.id
    version_id           = yandex_lockbox_secret_version_hashed.scheduler.id
    key                  = "access"
    environment_variable = "APP_ACCESS_KEY_ID"
  }

  secrets {
    id                   = yandex_lockbox_secret.scheduler.id
    version_id           = yandex_lockbox_secret_version_hashed.scheduler.id
    key                  = "secret"
    environment_variable = "APP_SECRET_ACCESS_KEY"
  }

  depends_on = [
    yandex_lockbox_secret_iam_binding.scheduler,
    yandex_ydb_database_iam_member.scheduler,
    yandex_resourcemanager_folder_iam_member.queue_writers
  ]
}

resource "yandex_function_iam_binding" "invoke_scheduler" {
  function_id = yandex_function.scheduler.id
  role        = "functions.functionInvoker"
  members     = ["serviceAccount:${yandex_iam_service_account.trigger.id}"]
}

resource "yandex_function_trigger" "timer" {
  name      = "${var.prefix}-timer"
  folder_id = var.folder_id

  timer {
    cron_expression = "* * * * ? *"
  }

  function {
    id                 = yandex_function.scheduler.id
    service_account_id = yandex_iam_service_account.trigger.id
  }

  depends_on = [yandex_function_iam_binding.invoke_scheduler]
}
