# 6·7단계 GCP 리소스. 실습 전용 프로젝트에서 실행할 것을 권장한다.
# (Binary Authorization 정책은 프로젝트 단위라 같은 프로젝트의 다른 서비스에도 영향을 준다.)
terraform {
  required_version = ">= 1.6"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0, < 8.13"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = ">= 6.0, < 8.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
