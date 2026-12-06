"""SIEM Webhook 수신 (REQ-02, T-01, T-05, T-10).

서명 방식: X-Signature: sha256=<hex(HMAC_SHA256(secret, f"{timestamp}.{raw_body}"))>
          X-Timestamp: <unix seconds>
타임스탬프를 서명에 포함하고 허용 오차를 둬서 재전송(replay)을 막는다.
"""

from __future__ import annotations

import hashlib
import hmac
import time

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import ValidationError

from ..models import SiemAlert, Ticket
from ..store import new_ticket_id

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

MAX_BODY_BYTES = 64 * 1024  # T-10: 비정상적으로 큰 요청은 파싱 전에 거절


def compute_signature(secret: bytes, timestamp: str, body: bytes) -> str:
    mac = hmac.new(secret, timestamp.encode() + b"." + body, hashlib.sha256)
    return "sha256=" + mac.hexdigest()


def _verify(request: Request, body: bytes) -> None:
    settings = request.app.state.settings
    signature = request.headers.get("X-Signature", "")
    timestamp = request.headers.get("X-Timestamp", "")

    if not signature or not timestamp.isdigit():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing signature")
    if abs(time.time() - int(timestamp)) > settings.webhook_max_skew_seconds:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "stale request")

    secret = settings.webhook_secret.get_secret_value().encode()
    expected = compute_signature(secret, timestamp, body)
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid signature")


@router.post("/siem", status_code=status.HTTP_201_CREATED)
async def receive_alert(request: Request) -> dict[str, str]:
    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        raise HTTPException(413, "payload too large")

    _verify(request, body)  # 서명 검증을 JSON 파싱보다 먼저 한다.

    try:
        alert = SiemAlert.model_validate_json(body)
    except ValidationError as exc:
        raise HTTPException(422, "invalid payload") from exc

    ticket = Ticket(
        id=new_ticket_id(),
        tenant_id=alert.tenant_id,
        title=f"[{alert.severity}] {alert.rule_name}",
        description=alert.summary,
    )
    request.app.state.store.add(ticket)
    return {"ticket_id": ticket.id}
