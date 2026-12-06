# 7단계: Cloud Run 서비스. 처음에는 Google 샘플 이미지로 만들고, 이후 이미지는 CI(deploy.yml)가 digest로 교체한다.
locals {
  services = {
    staging = "mst-staging"
    prod    = "mst-prod"
  }
}

resource "google_cloud_run_v2_service" "app" {
  for_each            = local.services
  name                = each.value
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  # Binary Authorization 정책을 적용한다 (서명·증명 없는 이미지는 배포 거부)
  binary_authorization {
    use_default = true
  }

  template {
    service_account = google_service_account.runtime.email

    scaling {
      max_instance_count = 3 # T-10: 요청 폭주 시 비용·자원 폭증 상한
    }

    containers {
      image = "us-docker.pkg.dev/cloudrun/container/hello"

      env {
        name = "MST_WEBHOOK_SECRET"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.app["webhook"].secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "MST_LAB_TOKENS_JSON"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.app["tokens"].secret_id
            version = "latest"
          }
        }
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }
    }
  }

  lifecycle {
    # 이미지는 CI 가 바꾸므로 Terraform 이 되돌리지 않게 한다
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_secret_manager_secret_iam_member.runtime_secrets]
}

# 앱이 자체 토큰 인증을 하므로 Cloud Run IAM 단계는 공개로 둔다 (실습 단순화).
# 운영에서는 IAP, API Gateway, 또는 Cloud Run IAM 인증을 앞에 두는 것을 검토한다.
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  for_each = google_cloud_run_v2_service.app
  name     = each.value.name
  location = each.value.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
