# 6단계: 이미지 저장소. 태그 덮어쓰기를 막아(immutable) 같은 태그로 다른 이미지가 들어오지 못하게 한다.
resource "google_artifact_registry_repository" "images" {
  #checkov:skip=CKV_GCP_84:실습은 Google 관리 키 사용. 운영 규정상 필요하면 kms_key_name 으로 CMEK 지정.
  location      = var.region
  repository_id = var.ar_repo_id
  format        = "DOCKER"
  description   = "mini-soc-ticket images"

  docker_config {
    immutable_tags = true
  }

  depends_on = [google_project_service.enabled]
}
