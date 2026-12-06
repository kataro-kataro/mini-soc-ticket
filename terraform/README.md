# GCP 리소스 (6·7단계)

실습 전용 GCP 프로젝트를 쓰세요. Binary Authorization 정책은 프로젝트 전체에 적용됩니다.
Cloud Run, KMS, Artifact Registry 사용량만큼 과금될 수 있습니다.

## 만드는 것

| 파일 | 리소스 | 역할 |
| --- | --- | --- |
| `wif.tf` | Workload Identity Pool, Provider | GitHub Actions 가 키 파일 없이 GCP 인증 (이 저장소 main 만 허용) |
| `iam.tf` | `mst-build`, `mst-deploy`, `mst-runtime` 서비스 계정 | 역할별 최소 권한 |
| `artifact_registry.tf` | Docker 저장소 (immutable tags) | 이미지 저장 |
| `binauthz.tf` | KMS 서명 키, Attestor, 정책 | 증명 없는 이미지 배포 차단 |
| `secrets.tf` | Secret Manager 시크릿 2개 | Webhook 키, 실습 토큰 |
| `storage.tf` | 증거 버킷 | 공개 차단, 균일 접근, 버전 관리 |
| `cloudrun.tf` | `mst-staging`, `mst-prod` | Binary Authorization 적용 |

## 적용 순서

```bash
cd terraform
cp example.tfvars terraform.tfvars   # 값 수정
gcloud auth application-default login
terraform init

# 1) 시크릿 그릇과 API 를 먼저 만든다 (Cloud Run 은 시크릿 값이 있어야 생성된다)
terraform apply -target=google_project_service.enabled -target=google_secret_manager_secret.app

# 2) 시크릿 값은 state 에 남지 않게 gcloud 로 넣는다
printf '%s' "$(openssl rand -hex 32)" | gcloud secrets versions add mst-webhook-secret --data-file=-
printf '%s' '{"lab-analyst-token":{"user_id":"alice","tenant_id":"tenant-a","role":"analyst"}}' \
  | gcloud secrets versions add mst-lab-tokens --data-file=-

# 3) 나머지 전부
terraform apply
```

## GitHub 저장소 Variables 등록

출력값을 그대로 Variables 로 넣습니다. 비밀이 아니므로 Secrets 가 아니라 Variables 입니다.

```bash
for k in GCP_PROJECT_ID GCP_REGION GCP_WIF_PROVIDER GCP_BUILD_SA GCP_DEPLOY_SA AR_REPO BINAUTHZ_ATTESTOR KMS_KEYRING KMS_KEY; do
  gh variable set "$k" --body "$(terraform output -raw "$k")"
done
```

## state 관리

`backend.tf.example` 을 참고해 GCS 원격 백엔드(버전 관리, 잠금)를 쓰세요. 로컬 `terraform.tfstate` 는 커밋하지 않습니다(.gitignore 처리됨).

## 정리

```bash
terraform destroy   # KMS 키는 prevent_destroy 로 보호되어 있으므로 필요하면 해당 블록을 먼저 지운다
```
