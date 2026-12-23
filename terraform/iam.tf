resource "yandex_iam_service_account" "web" {
  name      = "${var.prefix}-web"
  folder_id = var.folder_id
}

resource "yandex_iam_service_account" "worker" {
  name      = "${var.prefix}-worker"
  folder_id = var.folder_id
}

resource "yandex_iam_service_account" "scheduler" {
  name      = "${var.prefix}-scheduler"
  folder_id = var.folder_id
}

resource "yandex_iam_service_account" "trigger" {
  name      = "${var.prefix}-trigger"
  folder_id = var.folder_id
}

resource "yandex_iam_service_account" "gateway" {
  name      = "${var.prefix}-gateway"
  folder_id = var.folder_id
}
