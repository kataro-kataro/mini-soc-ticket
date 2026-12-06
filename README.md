# mini-soc-ticket — 코드 보안 실습 저장소

설계부터 운영까지 8단계 코드 보안 실습용 스타터 저장소입니다.
샘플 서비스는 SIEM 알림을 티켓으로 만드는 작은 FastAPI 앱(Mini SOC Ticket API)입니다.
단계별 설명은 함께 받은 HTML 학습 페이지를 보면서 진행합니다.

## 단계와 파일

| 단계 | 핵심 통제 | 이 저장소의 파일 |
| --- | --- | --- |
| 1. 설계 | 위협 모델, 보안 요구사항 | `docs/security/`, `.github/ISSUE_TEMPLATE/` |
| 2. 코드 작성 | 안전한 구현, pre-commit | `src/app/`, `tests/security/`, `.pre-commit-config.yaml`, `.semgrep/`, `.gitleaks.toml` |
| 3. 커밋·PR | 리뷰 강제, 의존성 검토 | `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/workflows/dependency-review.yml` |
| 4. CI 검사 | SAST, SCA, 시크릿, IaC, 워크플로 점검 | `.github/workflows/ci-security.yml`, `codeql.yml`, `.github/dependabot.yml` |
| 5. 빌드 | 최소 이미지, 스캔, SBOM | `Dockerfile`, `.github/workflows/build-sign.yml` |
| 6. 서명·저장 | cosign, 출처 증명, Binary Authorization 증명 | `build-sign.yml`, `terraform/` |
| 7. 배포 | 서명 검증, 승인 게이트, DAST | `.github/workflows/deploy.yml`, `.zap/`, `terraform/cloudrun.tf`, `local/` |
| 8. 운영 | 재스캔, 런타임·감사 로그 탐지 | `.github/workflows/rescan.yml`, `ops/` |

`labs/break-it/` 에는 일부러 취약하게 만드는 패치가 있습니다. 브랜치에서 적용해 어느 단계의 통제가 막는지 확인합니다.

## 빠른 시작 (로컬 실행)

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                       # 보안 테스트 26개
cp .env.example .env && set -a && source .env && set +a
PYTHONPATH=src uvicorn --factory app.main:create_app --port 8080
curl -H "Authorization: Bearer dev-analyst" localhost:8080/tickets  # gitleaks:allow (.env.example 의 실습용 더미 토큰)
```

## 처음 올릴 때

```bash
gh repo create mini-soc-ticket --public --source . --push
```

CODEOWNERS 의 `@your-id`, `@secops-reviewer` 를 실제 GitHub ID 로 바꾼 뒤 push 합니다.
public 저장소면 CodeQL, secret scanning, push protection, dependency review 를 무료로 쓸 수 있습니다.

## 배포 경로

- GCP 경로: `terraform/README.md` 를 따라 리소스를 만들고 저장소 Variables 를 등록하면 `build-sign.yml` → `deploy.yml` 이 Cloud Run 까지 배포합니다.
- 로컬 경로: Variables 없이 push 하면 GHCR 에 서명된 이미지까지 만들어지고, `local/README.md` 를 따라 kind + Kyverno 에 배포합니다.

## 검증 상태

이 저장소는 전달 전에 아래를 실행해 확인했습니다: `pytest`(26 통과), Semgrep 사내 룰, Bandit, Checkov(Terraform·Dockerfile·Kubernetes), actionlint, zizmor.
Docker 이미지 빌드와 `terraform validate`, 실제 GitHub·GCP 실행은 작성 환경에서 돌리지 못했으므로 첫 실행 때 오류가 나면 로그를 보고 조정합니다.
