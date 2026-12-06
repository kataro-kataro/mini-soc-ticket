# 이 값들을 GitHub 저장소 Variables 로 등록한다 (README 의 gh variable set 명령 참고).
output "GCP_PROJECT_ID" {
  value = var.project_id
}
output "GCP_REGION" {
  value = var.region
}
output "GCP_WIF_PROVIDER" {
  value = google_iam_workload_identity_pool_provider.github.name
}
output "GCP_BUILD_SA" {
  value = google_service_account.build.email
}
output "GCP_DEPLOY_SA" {
  value = google_service_account.deploy.email
}
output "AR_REPO" {
  value = google_artifact_registry_repository.images.repository_id
}
output "BINAUTHZ_ATTESTOR" {
  value = google_binary_authorization_attestor.ci.name
}
output "KMS_KEYRING" {
  value = google_kms_key_ring.binauthz.name
}
output "KMS_KEY" {
  value = google_kms_crypto_key.attestor.name
}
