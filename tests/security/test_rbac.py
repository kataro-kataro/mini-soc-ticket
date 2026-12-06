"""T-04 / REQ-03: 관리자 기능 접근 통제."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import bearer


def test_analyst_cannot_call_admin_api(client: TestClient, token_tenant_a: str) -> None:
    assert client.get("/admin/whoami", headers=bearer(token_tenant_a)).status_code == 403


def test_admin_can_call_admin_api(client: TestClient, token_admin_a: str) -> None:
    resp = client.get("/admin/whoami", headers=bearer(token_admin_a))
    assert resp.status_code == 200
    assert resp.json()["role"] == "admin"


def test_anonymous_cannot_call_admin_api(client: TestClient) -> None:
    assert client.get("/admin/whoami").status_code == 401
