# Data Flow Diagram: mini-soc-ticket

```mermaid
flowchart LR
  E1[E1 분석가]
  E2[E2 관리자]
  E3[E3 외부 SIEM]
  E4[E4 IdP]
  subgraph TB1["TB1 GCP 프로젝트"]
    P1((P1 티켓 API))
    subgraph TB2["TB2 데이터 계층"]
      D1[(D1 티켓 DB)]
      D2[(D2 증거 버킷)]
    end
  end
  E1 -->|F1 HTTPS| P1
  E2 -->|F1 HTTPS| P1
  E3 -->|F2 Webhook| P1
  P1 <-->|F3 OIDC| E4
  P1 -->|F4 SQL| D1
  P1 -->|F5 객체 업로드| D2
```

경계를 넘는 화살표(F1~F5)마다 입력 검증, 인증, 암호화를 어디서 하는지 [threat-model.md](threat-model.md) 6장에 적는다.
