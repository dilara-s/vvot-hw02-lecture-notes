variable "cloud_id" {
  description = "Yandex Cloud ID"
  type        = string
}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
}

variable "prefix" {
  description = "Common prefix for resource names"
  type        = string
  default     = "vvot18-hw02"
}
