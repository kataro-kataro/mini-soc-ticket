# 시크릿 "그릇"만 Terraform 으로 만든다. 값은 state 에 남지 않도록 gcloud 로 넣는다:
#   printf '%s' "$(openssl rand -hex 32)" | gcloud secrets versions add mst-webhook-secret --data-file=-
#   gcloud secrets versions add mst-lab-tokens --data-file=lab-tokens.json
locals {
  app_secrets = {
    webhook = "mst-webhook-secret"
    tokens  = "mst-lab-tokens"
  }
}

resource "google_secret_manager_secret" "app" {
  for_each  = local.app_secrets
  secret_id = each.value
  replication {
    auto {}
  }
  depends_on = [google_project_service.enabled]
}
