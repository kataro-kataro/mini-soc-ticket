"""저장소 계층.

실습에서는 메모리 저장소를 쓴다. 운영(Cloud SQL)으로 바꿀 때도
조회 메서드가 tenant_id를 반드시 인자로 받는 형태를 유지한다 (REQ-01, REQ-04).
"""

from __future__ import annotations

import uuid
from typing import Protocol

from .models import Ticket, TicketStatus


class TicketStore(Protocol):
    def get(self, ticket_id: str) -> Ticket | None: ...
    def list_for_tenant(self, tenant_id: str) -> list[Ticket]: ...
    def add(self, ticket: Ticket) -> Ticket: ...
    def set_status(self, ticket_id: str, status: TicketStatus) -> Ticket: ...
    def add_evidence(self, ticket_id: str, object_name: str) -> None: ...


class InMemoryTicketStore:
    def __init__(self) -> None:
        self._tickets: dict[str, Ticket] = {}

    def get(self, ticket_id: str) -> Ticket | None:
        return self._tickets.get(ticket_id)

    def list_for_tenant(self, tenant_id: str) -> list[Ticket]:
        return [t for t in self._tickets.values() if t.tenant_id == tenant_id]

    def add(self, ticket: Ticket) -> Ticket:
        self._tickets[ticket.id] = ticket
        return ticket

    def set_status(self, ticket_id: str, status: TicketStatus) -> Ticket:
        ticket = self._tickets[ticket_id]
        updated = ticket.model_copy(update={"status": status})
        self._tickets[ticket_id] = updated
        return updated

    def add_evidence(self, ticket_id: str, object_name: str) -> None:
        self._tickets[ticket_id].evidence.append(object_name)


def new_ticket_id() -> str:
    # 추측 가능한 순번 ID 대신 UUID를 쓴다. 단, ID가 추측 불가능해도 인가 검사는 생략하지 않는다.
    return str(uuid.uuid4())


# --- 운영용 SQL 예시 (REQ-04) -------------------------------------------------
# 좋은 예: 파라미터 바인딩
#   cur.execute("SELECT * FROM tickets WHERE id = %s AND tenant_id = %s", (ticket_id, tenant_id))
# 나쁜 예: 문자열 결합 -> Semgrep / CodeQL이 잡아야 한다 (2·4단계 실습)
#   cur.execute(f"SELECT * FROM tickets WHERE id = '{ticket_id}'")
