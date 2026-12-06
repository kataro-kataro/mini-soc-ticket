"""공통 fixture. 테넌트 A/B, 분석가/관리자 토큰, 티켓을 준비한다."""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.evidence import InMemoryEvidenceStorage
from app.main import create_app
from app.models import Ticket
from app.store import InMemoryTicketStore

WEBHOOK_SECRET = "test-webhook-secret"  # 테스트 전용 값 (gitleaks allowlist 대상)

TOKENS = {
    "tok-a-analyst": {"user_id": "alice", "tenant_id": "tenant-a", "role": "analyst"},
    "tok-a-admin": {"user_id": "adam", "tenant_id": "tenant-a", "role": "admin"},
    "tok-b-analyst": {"user_id": "bob", "tenant_id": "tenant-b", "role": "analyst"},
}


@pytest.fixture
def settings() -> Settings:
    return Settings(
        webhook_secret=SecretStr(WEBHOOK_SECRET),
        lab_tokens_json=SecretStr(json.dumps(TOKENS)),
        max_upload_bytes=1024,  # 테스트에서 크기 제한을 쉽게 확인하려고 작게 둔다
    )


@pytest.fixture
def store() -> InMemoryTicketStore:
    s = InMemoryTicketStore()
    s.add(Ticket(id="t-a-1", tenant_id="tenant-a", title="A alert", description="secret-a"))
    s.add(Ticket(id="t-b-1", tenant_id="tenant-b", title="B alert", description="secret-b"))
    return s


@pytest.fixture
def evidence() -> InMemoryEvidenceStorage:
    return InMemoryEvidenceStorage()


@pytest.fixture
def client(
    settings: Settings, store: InMemoryTicketStore, evidence: InMemoryEvidenceStorage
) -> Iterator[TestClient]:
    app = create_app(settings=settings, store=store, evidence=evidence)
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def token_tenant_a() -> str:
    return "tok-a-analyst"


@pytest.fixture
def token_admin_a() -> str:
    return "tok-a-admin"


@pytest.fixture
def ticket_id_tenant_a() -> str:
    return "t-a-1"


@pytest.fixture
def ticket_id_tenant_b() -> str:
    return "t-b-1"


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
