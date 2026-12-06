"""티켓 API (분석가용)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Request, UploadFile, status

from ..audit import audit
from ..auth import CurrentIdentity, authorize_ticket
from ..evidence import EvidenceStorage, content_matches_type
from ..models import StatusUpdate, Ticket
from ..store import TicketStore

router = APIRouter(prefix="/tickets", tags=["tickets"])

_CHUNK = 1024 * 1024


def _store(request: Request) -> TicketStore:
    return request.app.state.store


@router.get("", response_model=list[Ticket])
def list_tickets(request: Request, ident: CurrentIdentity) -> list[Ticket]:
    # REQ-01: 목록도 요청자 테넌트로만 필터링한다.
    return _store(request).list_for_tenant(ident.tenant_id)


@router.get("/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: str, request: Request, ident: CurrentIdentity) -> Ticket:
    return authorize_ticket(ident, _store(request).get(ticket_id))


@router.patch("/{ticket_id}/status", response_model=Ticket)
def update_status(
    ticket_id: str, body: StatusUpdate, request: Request, ident: CurrentIdentity
) -> Ticket:
    store = _store(request)
    ticket = authorize_ticket(ident, store.get(ticket_id))
    updated = store.set_status(ticket.id, body.status)
    # REQ-07: 누가, 언제, 무엇을, 변경 전후 값
    audit(ident, "ticket.status_change", ticket.id, ticket.status.value, updated.status.value)
    return updated


@router.post("/{ticket_id}/evidence", status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    ticket_id: str, file: UploadFile, request: Request, ident: CurrentIdentity
) -> dict[str, str]:
    store = _store(request)
    ticket = authorize_ticket(ident, store.get(ticket_id))
    settings = request.app.state.settings

    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type not in settings.allowed_upload_types:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "file type not allowed")

    # REQ-08: 전체를 메모리에 올리기 전에 크기 상한을 넘으면 중단한다.
    data = bytearray()
    while chunk := await file.read(_CHUNK):
        data.extend(chunk)
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(413, "file too large")

    if not content_matches_type(content_type, bytes(data[:16])):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "content does not match type")

    # 사용자가 보낸 파일명은 저장 경로에 쓰지 않는다 (경로 조작 방지).
    object_name = f"{ticket.tenant_id}/{ticket.id}/{uuid.uuid4()}"
    storage: EvidenceStorage = request.app.state.evidence
    storage.put(object_name, bytes(data), content_type)
    store.add_evidence(ticket.id, object_name)
    audit(ident, "ticket.evidence_upload", ticket.id, after=object_name)
    return {"object": object_name}
