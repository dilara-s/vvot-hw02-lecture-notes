resource "yandex_iam_service_account" "queue_manager" {
  name      = "${var.prefix}-queue-manager"
  folder_id = var.folder_id
}

resource "yandex_resourcemanager_folder_iam_member" "queue_admin" {
  folder_id = var.folder_id
  role      = "ymq.admin"
  member    = "serviceAccount:${yandex_iam_service_account.queue_manager.id}"
}

resource "yandex_iam_service_account_static_access_key" "queue_manager" {
  service_account_id = yandex_iam_service_account.queue_manager.id
  depends_on         = [yandex_resourcemanager_folder_iam_member.queue_admin]
}

resource "yandex_message_queue" "jobs" {
  name                       = "${var.prefix}-jobs"
  visibility_timeout_seconds = 900
  receive_wait_time_seconds  = 20
  message_retention_seconds  = 345600

  access_key = yandex_iam_service_account_static_access_key.queue_manager.access_key
  secret_key = yandex_iam_service_account_static_access_key.queue_manager.secret_key
}

resource "yandex_resourcemanager_folder_iam_member" "queue_writers" {
  for_each = {
    web       = yandex_iam_service_account.web.id
    scheduler = yandex_iam_service_account.scheduler.id
  }

  folder_id = var.folder_id
  role      = "ymq.writer"
  member    = "serviceAccount:${each.value}"
}

resource "yandex_resourcemanager_folder_iam_member" "queue_reader" {
  folder_id = var.folder_id
  role      = "ymq.reader"
  member    = "serviceAccount:${yandex_iam_service_account.trigger.id}"
}
