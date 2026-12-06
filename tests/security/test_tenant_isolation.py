"""T-03 / REQ-01: 테넌트 간 격리 (IDOR)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import bearer


def test_other_tenant_ticket_is_forbidden(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_b: str
) -> None:
    resp = client.get(f"/tickets/{ticket_id_tenant_b}", headers=bearer(token_tenant_a))
    assert resp.status_code == 403
    assert "secret-b" not in resp.text  # 티켓 본문이 새지 않아야 함


def test_own_ticket_is_readable(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str
) -> None:
    resp = client.get(f"/tickets/{ticket_id_tenant_a}", headers=bearer(token_tenant_a))
    assert resp.status_code == 200
    assert resp.json()["tenant_id"] == "tenant-a"


def test_list_returns_only_own_tenant(client: TestClient, token_tenant_a: str) -> None:
    resp = client.get("/tickets", headers=bearer(token_tenant_a))
    assert resp.status_code == 200
    assert {t["tenant_id"] for t in resp.json()} == {"tenant-a"}


def test_other_tenant_status_change_is_forbidden(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_b: str
) -> None:
    resp = client.patch(
        f"/tickets/{ticket_id_tenant_b}/status",
        json={"status": "closed"},
        headers=bearer(token_tenant_a),
    )
    assert resp.status_code == 403


def test_missing_token_is_unauthorized(client: TestClient, ticket_id_tenant_a: str) -> None:
    assert client.get(f"/tickets/{ticket_id_tenant_a}").status_code == 401


def test_invalid_token_is_unauthorized(client: TestClient, ticket_id_tenant_a: str) -> None:
    resp = client.get(f"/tickets/{ticket_id_tenant_a}", headers=bearer("forged"))
    assert resp.status_code == 401
