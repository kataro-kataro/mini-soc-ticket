# 8단계: Google SecOps 탐지 룰 (YARA-L 2.0)

파이프라인과 앱이 남긴 로그로 공급망 공격·내부자 위협·IDOR 탐색을 탐지하는 예시 룰이다.

| 파일 | 로그 소스 | 탐지 대상 | 연결된 위협 |
| --- | --- | --- | --- |
| `github_protection_weakened.yaral` | GitHub audit log | 브랜치 보호·Ruleset 삭제·완화 | 파이프라인 통제 무력화 |
| `github_push_protection_bypass.yaral` | GitHub audit log | 시크릿 push 차단 우회 | T-11 |
| `mst_cross_tenant_probing.yaral` | Cloud Run 앱 로그 (`authz.denied`) | 짧은 시간 다수의 타 테넌트 접근 시도 | T-03 |

## 주의: UDM 필드는 테넌트의 파서 기준으로 확인할 것

이 룰들은 학습용 초안이다. 로그 타입 이름(`GITHUB` 등)과 원본 필드가 어느 UDM 필드에
매핑되는지는 SecOps 인스턴스의 파서 버전에 따라 다르다. 배포 전에 UDM Search 로
실제 이벤트를 하나 조회해 `metadata.product_event_type`, `principal.user.userid` 등
필드 위치를 확인하고 룰을 맞춘다.

## 로그 수집 경로

- GitHub audit log: Organization/Enterprise 의 audit log streaming → SecOps Feed
  (개인 계정 저장소는 audit log streaming 이 없으므로 Organization 에서 실습)
- Cloud Run 앱 로그: Cloud Logging → SecOps GCP 로그 수집 설정 (앱은 `log_type=audit` JSON 을 stdout 으로 남김)
