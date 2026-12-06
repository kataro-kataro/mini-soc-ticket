# REQ-05 / T-07: 증거 버킷. 공개 차단과 균일 접근을 강제한다.
resource "google_storage_bucket" "evidence" {
  #checkov:skip=CKV_GCP_62:실습 비용 절감을 위해 접근 로그 버킷은 생략. 운영에서는 Data Access 감사 로그로 대체.
  name     = "${var.project_id}-mst-evidence"
  location = var.region

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  versioning {
    enabled = true # 증거 변조·삭제 대비
  }

  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type = "Delete"
    }
  }
}
