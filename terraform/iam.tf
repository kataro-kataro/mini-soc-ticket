# 6·7단계: 역할별 서비스 계정을 나누고 리소스 단위로 최소 권한만 준다 (REQ-06, T-12).
# 프로젝트 전체 Editor/Owner 는 쓰지 않는다.

resource "google_service_account" "build" {
  account_id   = "mst-build"
  display_name = "mini-soc-ticket CI build (image push, attestation)"
}

resource "google_service_account" "deploy" {
  account_id   = "mst-deploy"
  display_name = "mini-soc-ticket CD deploy"
}

resource "google_service_account" "runtime" {
  account_id   = "mst-runtime"
  display_name = "mini-soc-ticket Cloud Run runtime"
}

# --- GitHub Actions 가 build / deploy SA 로 가장(impersonate)할 수 있게 허용 ---
resource "google_service_account_iam_member" "build_wif" {
  service_account_id = google_service_account.build.name
  role               = "roles/iam.workloadIdentityUser"
  member             = local.github_principal
}

resource "google_service_account_iam_member" "deploy_wif" {
  service_account_id = google_service_account.deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = local.github_principal
}

# --- build SA: 이미지 push + Binary Authorization 증명 생성 ---
resource "google_artifact_registry_repository_iam_member" "build_writer" {
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.build.email}"
}

resource "google_kms_crypto_key_iam_member" "build_signer" {
  crypto_key_id = google_kms_crypto_key.attestor.id
  role          = "roles/cloudkms.signerVerifier"
  member        = "serviceAccount:${google_service_account.build.email}"
}

resource "google_binary_authorization_attestor_iam_member" "build_attestor_viewer" {
  attestor = google_binary_authorization_attestor.ci.name
  role     = "roles/binaryauthorization.attestorsViewer"
  member   = "serviceAccount:${google_service_account.build.email}"
}

resource "google_container_analysis_note_iam_member" "build_note_attacher" {
  note   = google_container_analysis_note.attestor.name
  role   = "roles/containeranalysis.notes.attacher"
  member = "serviceAccount:${google_service_account.build.email}"
}

resource "google_project_iam_member" "build_occurrences" {
  project = var.project_id
  role    = "roles/containeranalysis.occurrences.editor"
  member  = "serviceAccount:${google_service_account.build.email}"
}

# --- deploy SA: Cloud Run 리비전 배포 + 런타임 SA 지정 ---
# 실습 안정성을 위해 프로젝트 수준으로 부여한다.
# 도전 과제: google_cloud_run_v2_service_iam_member 로 서비스 단위까지 좁혀 보기.
resource "google_project_iam_member" "deploy_developer" {
  project = var.project_id
  role    = "roles/run.developer"
  member  = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_service_account_iam_member" "deploy_acts_as_runtime" {
  service_account_id = google_service_account.runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deploy.email}"
}

# --- runtime SA: 증거 버킷 쓰기 + 필요한 시크릿 읽기만 ---
resource "google_storage_bucket_iam_member" "runtime_evidence_writer" {
  bucket = google_storage_bucket.evidence.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${google_service_account.runtime.email}"
}

resource "google_secret_manager_secret_iam_member" "runtime_secrets" {
  for_each  = google_secret_manager_secret.app
  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runtime.email}"
}
