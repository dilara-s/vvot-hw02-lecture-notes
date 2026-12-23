resource "yandex_serverless_container" "worker" {
  name               = "${var.prefix}-worker"
  folder_id          = var.folder_id
  service_account_id = yandex_iam_service_account.worker.id

  cores             = 1
  memory            = 2048
  concurrency       = 1
  execution_timeout = "600s"

  image {
    url = local.image_url

    environment = {
      FOLDER_ID    = var.folder_id
      BUCKET_NAME  = yandex_storage_bucket.notes.bucket
      YDB_ENDPOINT = trimsuffix(split("?", yandex_ydb_database_serverless.notes.ydb_full_endpoint)[0], "/")
      YDB_DATABASE = yandex_ydb_database_serverless.notes.database_path
      YDB_TABLE    = yandex_ydb_table.jobs.path
    }
  }

  depends_on = [
    terraform_data.image,
    yandex_container_registry_iam_binding.worker_pull,
    yandex_ydb_database_iam_member.writers,
    yandex_resourcemanager_folder_iam_member.worker_speechkit,
    yandex_resourcemanager_folder_iam_member.worker_yandexgpt
  ]
}

resource "yandex_serverless_container_iam_binding" "invoke_worker" {
  container_id = yandex_serverless_container.worker.id
  role         = "serverless.containers.invoker"
  members      = ["serviceAccount:${yandex_iam_service_account.trigger.id}"]
}

resource "yandex_function_trigger" "jobs" {
  name      = "${var.prefix}-jobs-trigger"
  folder_id = var.folder_id

  message_queue {
    queue_id           = yandex_message_queue.jobs.arn
    service_account_id = yandex_iam_service_account.trigger.id
    batch_size         = "1"
    batch_cutoff       = "0"
  }

  container {
    id                 = yandex_serverless_container.worker.id
    service_account_id = yandex_iam_service_account.trigger.id
  }

  depends_on = [
    yandex_serverless_container_iam_binding.invoke_worker,
    yandex_resourcemanager_folder_iam_member.queue_reader
  ]
}
