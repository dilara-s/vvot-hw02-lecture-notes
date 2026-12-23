resource "yandex_resourcemanager_folder_iam_member" "worker_speechkit" {
  folder_id = var.folder_id
  role      = "ai.speechkit-stt.user"
  member    = "serviceAccount:${yandex_iam_service_account.worker.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "worker_yandexgpt" {
  folder_id = var.folder_id
  role      = "ai.languageModels.user"
  member    = "serviceAccount:${yandex_iam_service_account.worker.id}"
}
