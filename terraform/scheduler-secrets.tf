resource "yandex_iam_service_account_static_access_key" "scheduler" {
  service_account_id = yandex_iam_service_account.scheduler.id
}

resource "yandex_lockbox_secret" "scheduler" {
  name      = "${var.prefix}-scheduler-keys"
  folder_id = var.folder_id
}

resource "yandex_lockbox_secret_version_hashed" "scheduler" {
  secret_id    = yandex_lockbox_secret.scheduler.id
  key_1        = "access"
  text_value_1 = sensitive(yandex_iam_service_account_static_access_key.scheduler.access_key)
  key_2        = "secret"
  text_value_2 = sensitive(yandex_iam_service_account_static_access_key.scheduler.secret_key)
}

resource "yandex_lockbox_secret_iam_binding" "scheduler" {
  secret_id = yandex_lockbox_secret.scheduler.id
  role      = "lockbox.payloadViewer"
  members   = ["serviceAccount:${yandex_iam_service_account.scheduler.id}"]
}
