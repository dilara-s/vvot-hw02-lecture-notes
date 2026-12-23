resource "yandex_storage_bucket_iam_binding" "worker" {
  bucket  = yandex_storage_bucket.notes.bucket
  role    = "storage.uploader"
  members = ["serviceAccount:${yandex_iam_service_account.worker.id}"]
}

resource "yandex_storage_bucket_iam_binding" "web" {
  bucket  = yandex_storage_bucket.notes.bucket
  role    = "storage.viewer"
  members = ["serviceAccount:${yandex_iam_service_account.web.id}"]
}

resource "yandex_storage_bucket_iam_binding" "scheduler" {
  bucket  = yandex_storage_bucket.notes.bucket
  role    = "storage.editor"
  members = ["serviceAccount:${yandex_iam_service_account.scheduler.id}"]

  depends_on = [yandex_storage_bucket_policy.notes]
}
