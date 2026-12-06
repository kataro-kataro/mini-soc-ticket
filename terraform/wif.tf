# 4·6단계: GitHub Actions → GCP 인증을 서비스 계정 키 없이 처리 (Workload Identity Federation)
resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github-actions"
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.enabled]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  #checkov:skip=CKV_GCP_125:sub 대신 repository + ref 클레임으로 제한한다. Environments 를 쓰면 sub 값이 job 마다 달라지기 때문.
  # 더 강하게: 저장소 이름 재사용(삭제 후 같은 이름 생성) 공격까지 막으려면 assertion.repository_id(숫자 ID)로 비교한다.
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }

  # 핵심 통제: 이 저장소의 main 브랜치에서 온 토큰만 받는다.
  # 이 조건이 없으면 GitHub의 아무 저장소나 이 풀로 토큰 교환을 시도할 수 있다.
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

locals {
  github_principal = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}
