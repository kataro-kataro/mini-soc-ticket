# 깨뜨려 보기 실습 (break-it)

각 패치는 실제로 자주 생기는 실수를 재현합니다. 반드시 새 브랜치에서 적용하고 PR 을 열어,
어느 통제가 어떤 메시지로 막는지 확인합니다. main 에 머지하지 마세요.

```bash
git switch -c break/01-idor
git apply labs/break-it/01-idor.patch
git commit -am "break: 01-idor" && git push -u origin HEAD
gh pr create --fill
```

| 패치 | 재현하는 실수 | 막혀야 하는 곳 | 단계 |
| --- | --- | --- | --- |
| `01-idor.patch` | 티켓 조회에서 인가 검사 제거 | `security-tests`(pytest), `sast`(Semgrep 사내 룰) | 2, 4 |
| `02-sql-injection.patch` | f-string 으로 SQL 조립 | pre-commit, `sast`(Semgrep, Bandit B608), CodeQL | 2, 4 |
| `03-hardcoded-secret.sh` | 코드에 GitHub 토큰 하드코딩 (스크립트로 생성) | pre-commit gitleaks, GitHub push protection, `secret-scan` | 2, 3, 4 |
| `04-public-bucket.patch` | 증거 버킷 공개 | `sca-and-iac`(Checkov CKV_GCP_114, CKV_GCP_28) | 4 |
| `05-root-container.patch` | `latest` 태그, root 실행, 단일 스테이지 | `sca-and-iac`(Checkov CKV_DOCKER_3, CKV_DOCKER_7) | 4, 5 |
| `06-workflow-injection.patch` | `pull_request_target` + PR 코드 실행 + 제목 템플릿 주입 | `workflow-audit`(zizmor), CodeQL(actions) | 4 |

확인 후 브랜치는 PR 을 닫고 삭제합니다.

```bash
gh pr close --delete-branch
```
