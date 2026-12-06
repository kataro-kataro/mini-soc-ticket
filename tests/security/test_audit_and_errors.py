"""T-09 / REQ-07: 감사 로그. T-08: 에러 정보 노출. 보안 헤더."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi.testclient import TestClient

from tests.conftest import bearer


def test_status_change_is_audited(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="mini_soc_ticket.audit"):
        resp = client.patch(
            f"/tickets/{ticket_id_tenant_a}/status",
            json={"status": "closed"},
            headers=bearer(token_tenant_a),
        )
    assert resp.status_code == 200
    records = [json.loads(r.getMessage()) for r in caplog.records if r.name == "mini_soc_ticket.audit"]
    assert records, "감사 로그가 남지 않았다"
    rec = records[-1]
    assert rec["actor"] == "alice"
    assert rec["action"] == "ticket.status_change"
    assert (rec["before"], rec["after"]) == ("open", "closed")


def test_cross_tenant_attempt_is_audited(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_b: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="mini_soc_ticket.audit"):
        client.get(f"/tickets/{ticket_id_tenant_b}", headers=bearer(token_tenant_a))
    actions = [json.loads(r.getMessage())["action"] for r in caplog.records if r.name == "mini_soc_ticket.audit"]
    assert "authz.denied" in actions


def test_unhandled_error_hides_details(client: TestClient) -> None:
    app = client.app

    @app.get("/boom")  # type: ignore[attr-defined]
    def boom() -> None:
        raise RuntimeError("db password=hunter2 at 10.0.0.5")

    resp = client.get("/boom")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "internal error"}
    assert "hunter2" not in resp.text


def test_security_headers_present(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


def test_api_docs_are_disabled(client: TestClient) -> None:
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
