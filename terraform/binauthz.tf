# 6·7단계: Binary Authorization
# CI(build SA)가 KMS 키로 서명한 증명(attestation)이 있는 이미지만 Cloud Run 에 배포된다.

resource "google_kms_key_ring" "binauthz" {
  name       = "mst-binauthz"
  location   = var.region
  depends_on = [google_project_service.enabled]
}

resource "google_kms_crypto_key" "attestor" {
  #checkov:skip=CKV_GCP_43:비대칭 서명 키는 자동 순환(rotation_period)을 지원하지 않는다. 수동 순환 절차로 관리.
  name     = "ci-attestor"
  key_ring = google_kms_key_ring.binauthz.id
  purpose  = "ASYMMETRIC_SIGN"

  version_template {
    algorithm        = "EC_SIGN_P256_SHA256"
    protection_level = "SOFTWARE"
  }

  lifecycle {
    prevent_destroy = true
  }
}

data "google_kms_crypto_key_version" "attestor" {
  crypto_key = google_kms_crypto_key.attestor.id
}

resource "google_container_analysis_note" "attestor" {
  name = "mst-ci-attestor-note"
  attestation_authority {
    hint {
      human_readable_name = "mini-soc-ticket CI attestor"
    }
  }
  depends_on = [google_project_service.enabled]
}

resource "google_binary_authorization_attestor" "ci" {
  name = "mst-ci-attestor"
  attestation_authority_note {
    note_reference = google_container_analysis_note.attestor.name
    public_keys {
      id = data.google_kms_crypto_key_version.attestor.id
      pkix_public_key {
        public_key_pem      = data.google_kms_crypto_key_version.attestor.public_key[0].pem
        signature_algorithm = data.google_kms_crypto_key_version.attestor.public_key[0].algorithm
      }
    }
  }
}

resource "google_binary_authorization_policy" "policy" {
  depends_on = [google_project_service.enabled]

  global_policy_evaluation_mode = "ENABLE"

  # Terraform 이 처음 서비스를 만들 때 쓰는 Google 샘플 이미지만 예외.
  # 예외 목록은 공격자가 노리는 우회 경로이므로 최소로 유지하고 리뷰 대상에 둔다.
  admission_whitelist_patterns {
    name_pattern = "us-docker.pkg.dev/cloudrun/container/hello*"
  }

  default_admission_rule {
    evaluation_mode         = "REQUIRE_ATTESTATION"
    enforcement_mode        = "ENFORCED_BLOCK_AND_AUDIT_LOG"
    require_attestations_by = [google_binary_authorization_attestor.ci.name]
  }
}
