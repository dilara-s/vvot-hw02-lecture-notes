resource "yandex_iam_service_account_static_access_key" "web" {
  service_account_id = yandex_iam_service_account.web.id
}

resource "yandex_lockbox_secret" "web" {
  name      = "${var.prefix}-web-keys"
  folder_id = var.folder_id
}

resource "yandex_lockbox_secret_version_hashed" "web" {
  secret_id    = yandex_lockbox_secret.web.id
  key_1        = "access"
  text_value_1 = sensitive(yandex_iam_service_account_static_access_key.web.access_key)
  key_2        = "secret"
  text_value_2 = sensitive(yandex_iam_service_account_static_access_key.web.secret_key)
}

resource "yandex_lockbox_secret_iam_binding" "web" {
  secret_id = yandex_lockbox_secret.web.id
  role      = "lockbox.payloadViewer"
  members   = ["serviceAccount:${yandex_iam_service_account.web.id}"]
}
