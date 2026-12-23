resource "yandex_function_iam_binding" "gateway_invoke" {
  function_id = yandex_function.web.id
  role        = "functions.functionInvoker"
  members     = ["serviceAccount:${yandex_iam_service_account.gateway.id}"]
}

resource "yandex_api_gateway" "web" {
  name      = "${var.prefix}-api"
  folder_id = var.folder_id

  spec = templatefile("${path.module}/openapi.yaml", {
    service_account_id = yandex_iam_service_account.gateway.id
    function_id        = yandex_function.web.id
  })

  depends_on = [yandex_function_iam_binding.gateway_invoke]
}

output "web_url" {
  description = "Public URL of the lecture notes application"
  value       = "https://${yandex_api_gateway.web.domain}"
}
