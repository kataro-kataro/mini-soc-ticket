variable "project_id" {
  description = "실습용 GCP 프로젝트 ID"
  type        = string
}

variable "region" {
  description = "리전 (서울: asia-northeast3)"
  type        = string
  default     = "asia-northeast3"
}

variable "github_repository" {
  description = "WIF 를 허용할 GitHub 저장소 (owner/repo). 이 저장소의 main 브랜치만 인증된다."
  type        = string
}

variable "ar_repo_id" {
  description = "Artifact Registry 저장소 ID"
  type        = string
  default     = "mst"
}
