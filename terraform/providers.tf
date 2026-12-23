terraform {
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "0.268.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.8"
    }
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
}
