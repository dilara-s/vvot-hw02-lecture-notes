resource "yandex_container_registry" "notes" {
  name      = "${var.prefix}-registry"
  folder_id = var.folder_id
}

resource "yandex_container_registry_iam_binding" "worker_pull" {
  registry_id = yandex_container_registry.notes.id
  role        = "container-registry.images.puller"

  members = [
    "serviceAccount:${yandex_iam_service_account.worker.id}"
  ]
}

output "registry_id" {
  description = "Container Registry ID for the worker image"
  value       = yandex_container_registry.notes.id
}
