# Threat Model: mini-soc-ticket

| 항목 | 내용 |
| --- | --- |
| 버전 | v0.1 |
| 작성자 | @your-id |
| 리뷰어 | @secops-reviewer |
| 마지막 검토일 | YYYY-MM-DD |
| 관련 PR / Issue | #1 |

## 1. 범위와 가정

- 범위: 티켓 API(P1), 티켓 DB(D1), 증거 버킷(D2), SIEM Webhook 수신(F2)
- 범위 밖: IdP 자체 보안, GCP 플랫폼 보안
- 가정: 모든 외부 통신은 TLS, Cloud Run은 공개 인그레스, 여러 고객사(테넌트)의 티켓이 한 DB에 공존

## 2. 자산

| 자산 | 위치 | 중요도 | 이유 |
| --- | --- | --- | --- |
| 고객사 알림·티켓 데이터 | D1 | 높음 | 테넌트 간 노출 시 계약 위반 |
| 증거 파일 | D2 | 높음 | 침해 증거, 개인정보 포함 가능 |
| 분석가 세션 토큰 | F1 | 높음 | 탈취 시 분석가 권한 사용 |
| Webhook 서명 키 | Secret Manager | 높음 | 유출 시 가짜 알림 주입 |
| 서비스 계정 권한 | P1 | 높음 | 과다 권한 시 피해 확산 |
| 감사 로그 | Cloud Logging | 중간 | 사고 조사·부인 방지 근거 |

## 3. 데이터 흐름도와 신뢰 경계

[dfd.md](dfd.md) 참고.

| 흐름 | 출발 → 도착 | 데이터 | 넘는 경계 |
| --- | --- | --- | --- |
| F1 | E1·E2 → P1 | 세션, 티켓 요청, 증거 파일 | TB1 |
| F2 | E3 → P1 | 알림 JSON (Webhook) | TB1 |
| F3 | P1 ↔ E4 | OIDC 인증 | TB1 |
| F4 | P1 → D1 | SQL | TB2 |
| F5 | P1 → D2 | 증거 객체 | TB2 |

## 4. 위협 목록 (STRIDE)

| ID | 대상 | STRIDE | 위협 시나리오 | 대응 방향 |
| --- | --- | --- | --- | --- |
| T-01 | F2, P1 | S | 공격자가 SIEM을 사칭해 가짜 알림 Webhook을 보낸다 | HMAC 서명, 타임스탬프 |
| T-02 | E1 | S | 세션 토큰을 탈취해 분석가로 위장한다 | 짧은 토큰 수명, IdP MFA |
| T-03 | P1, D1 | E | 티켓 ID만 바꿔 다른 고객사 티켓을 조회한다 (IDOR) | 객체 단위 인가 |
| T-04 | P1 | E | 일반 분석가가 관리자 API를 호출한다 | 서버 측 RBAC |
| T-05 | F2, D1 | T | Webhook 필드로 SQL 인젝션을 시도한다 | 파라미터 바인딩, 스키마 검증 |
| T-06 | F1, D2 | T | 웹셸·초대형 파일을 업로드한다 | MIME·매직 바이트, 크기 제한 |
| T-07 | D2 | I | 증거 버킷이 공개로 설정된다 | Public access prevention |
| T-08 | P1 | I | 에러 응답에 내부 정보가 노출된다 | 공통 에러 핸들러 |
| T-09 | P1 | R | 티켓 처리 후 부인한다 | 감사 로그 |
| T-10 | F2, P1 | D | Webhook 폭주로 API가 마비된다 | 본문 크기 제한, 최대 인스턴스 |
| T-11 | F4, D1 | I | 하드코딩된 자격증명이 유출된다 | Secret Manager, gitleaks |
| T-12 | P1 | E | 서비스 계정이 과다 권한을 가진다 | 전용 SA, 최소 권한 |

## 5. 위험 평가

| ID | L | I | 점수 | 등급 | 전략 |
| --- | --- | --- | --- | --- | --- |
| T-03 | 3 | 3 | 9 | 높음 | 완화 |
| T-01 | 3 | 2 | 6 | 높음 | 완화 |
| T-04 | 2 | 3 | 6 | 높음 | 완화 |
| T-05 | 2 | 3 | 6 | 높음 | 완화 |
| T-07 | 2 | 3 | 6 | 높음 | 완화 |
| T-12 | 2 | 3 | 6 | 높음 | 완화 |
| T-02 | 2 | 2 | 4 | 중간 | 완화·이전 |
| T-06 | 2 | 2 | 4 | 중간 | 완화 |
| T-09 | 2 | 2 | 4 | 중간 | 완화 |
| T-10 | 2 | 2 | 4 | 중간 | 완화 |
| T-08 | 3 | 1 | 3 | 중간 | 완화 |
| T-11 | 1 | 3 | 3 | 중간 | 회피 |

## 6. 보안 요구사항과 추적

| 요구사항 | 내용 | 위협 | 구현 위치 | 검증 |
| --- | --- | --- | --- | --- |
| REQ-01 | 티켓 접근 시 테넌트 일치 확인 | T-03 | `src/app/auth.py` `authorize_ticket` | `tests/security/test_tenant_isolation.py`, Semgrep `mst-ticket-read-without-authz` |
| REQ-02 | Webhook HMAC + 5분 타임스탬프 | T-01 | `src/app/routers/webhook.py` | `tests/security/test_webhook_auth.py` |
| REQ-03 | 관리자 API 서버 측 역할 확인 | T-04 | `src/app/routers/admin.py` | `tests/security/test_rbac.py` |
| REQ-04 | 파라미터 바인딩만 사용 | T-05 | `src/app/store.py` | Semgrep `mst-sql-string-building`, Bandit B608 |
| REQ-05 | 버킷 공개 차단, 균일 접근 | T-07 | `terraform/storage.tf` | Checkov |
| REQ-06 | 서비스 계정 최소 권한 | T-12 | `terraform/iam.tf` | Checkov, 리뷰 |
| REQ-07 | 상태 변경 감사 로그 | T-09 | `src/app/audit.py` | `tests/security/test_audit_and_errors.py` |
| REQ-08 | 업로드 MIME 허용 목록, 20MB | T-06 | `src/app/routers/tickets.py` | `tests/security/test_upload.py` |

## 7. 남은 위험 (수용)

| ID | 내용 | 수용 사유 | 승인자 |
| --- | --- | --- | --- |
| - | (예: IdP 장애 시 로그인 불가) | 가용성보다 인증 위임의 이점이 큼 | @secops-reviewer |
