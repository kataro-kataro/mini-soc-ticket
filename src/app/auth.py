"""인증과 인가.

설계 포인트
- 토큰 검증은 TokenVerifier 프로토콜 뒤에 숨긴다. 실습은 정적 토큰, 운영은 OIDC 검증기로 교체.
- 인가(테넌트, 역할)는 라우터가 아니라 이 모듈의 의존성 함수에서 한 번만 정의해 재사용한다.
"""

from __future__ import annotations

import hmac
import json
from typing import Annotated, Protocol

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .audit import audit
from .models import Identity, Role, Ticket

_bearer = HTTPBearer(auto_error=False)


class TokenVerifier(Protocol):
    def verify(self, token: str) -> Identity | None: ...


class StaticTokenVerifier:
    """실습 전용. 운영 환경에서 쓰지 않는다."""

    def __init__(self, tokens_json: str) -> None:
        raw: dict[str, dict[str, str]] = json.loads(tokens_json or "{}")
        self._tokens = {tok: Identity(**ident) for tok, ident in raw.items()}

    def verify(self, token: str) -> Identity | None:
        # 상수 시간 비교로 토큰 추측 시 타이밍 차이를 줄인다.
        for known, ident in self._tokens.items():
            if hmac.compare_digest(known.encode(), token.encode()):
                return ident
        return None


def get_identity(
    request: Request,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Identity:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "authentication required")
    verifier: TokenVerifier = request.app.state.verifier
    ident = verifier.verify(creds.credentials)
    if ident is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token")
    return ident


CurrentIdentity = Annotated[Identity, Depends(get_identity)]


def require_admin(ident: CurrentIdentity) -> Identity:
    """REQ-03: 관리자 기능은 서버에서 역할을 확인한다 (UI 숨김에 의존하지 않음)."""
    if ident.role is not Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin role required")
    return ident


def authorize_ticket(ident: Identity, ticket: Ticket | None) -> Ticket:
    """REQ-01: 객체 단위 인가. 모든 티켓 접근은 이 함수를 거친다.

    존재하지 않는 티켓은 404, 다른 테넌트 티켓은 403.
    (트레이드오프: 둘 다 404로 응답하면 ID 존재 여부 노출을 줄일 수 있다.)
    """
    if ticket is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    if not hmac.compare_digest(ticket.tenant_id, ident.tenant_id):
        # 8단계 탐지용: 다른 테넌트 티켓 접근 시도를 남긴다 (IDOR 탐색 징후)
        audit(ident, "authz.denied", ticket.id, after={"ticket_tenant": ticket.tenant_id})
        raise HTTPException(status.HTTP_403_FORBIDDEN, "forbidden")
    return ticket
