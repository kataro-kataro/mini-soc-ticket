locals {
  services = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "containerscanning.googleapis.com", # Artifact Registry 자동 취약점 스캔
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "binaryauthorization.googleapis.com",
    "containeranalysis.googleapis.com",
    "cloudkms.googleapis.com",
    "secretmanager.googleapis.com",
  ]
}

resource "google_project_service" "enabled" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}
