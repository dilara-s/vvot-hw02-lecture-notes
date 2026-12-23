locals {
  worker_dir = "${path.module}/../worker"
  sources    = setunion(fileset(local.worker_dir, "*.py"), toset(["Dockerfile", "requirements.txt", ".dockerignore"]))

  build_id = substr(sha256(jsonencode({
    for f in local.sources : f => filesha256("${local.worker_dir}/${f}")
  })), 0, 16)

  image_url = "cr.yandex/${yandex_container_registry.notes.id}/worker:hw02-${local.build_id}"
}

resource "terraform_data" "cleanup" {
  triggers_replace = yandex_container_registry.notes.id

  provisioner "local-exec" {
    when    = destroy
    command = "python3 image.py clean"

    environment = {
      REGISTRY_ID = self.triggers_replace
    }
  }
}

resource "terraform_data" "image" {
  triggers_replace = local.image_url

  provisioner "local-exec" {
    command = "python3 image.py push"

    environment = {
      IMAGE_URL = local.image_url
    }
  }

  depends_on = [terraform_data.cleanup]
}
