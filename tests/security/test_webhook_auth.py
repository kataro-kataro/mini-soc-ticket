"""T-01 / REQ-02: Webhook 서명과 재전송 방지. T-05: 입력 스키마."""

from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.routers.webhook import compute_signature
from tests.conftest import WEBHOOK_SECRET

ALERT = {"tenant_id": "tenant-a", "rule_name": "brute force", "severity": "high"}


def signed_headers(body: bytes, ts: int | None = None, secret: str = WEBHOOK_SECRET) -> dict[str, str]:
    stamp = str(ts if ts is not None else int(time.time()))
    return {
        "X-Timestamp": stamp,
        "X-Signature": compute_signature(secret.encode(), stamp, body),
        "Content-Type": "application/json",
    }


@pytest.mark.parametrize(
    "headers",
    [
        {},                                                         # 서명 없음
        {"X-Timestamp": str(int(time.time())), "X-Signature": "sha256=deadbeef"},  # 틀린 서명
    ],
)
def test_unsigned_webhook_is_rejected(client: TestClient, headers: dict[str, str]) -> None:
    resp = client.post("/webhooks/siem", content=json.dumps(ALERT), headers=headers)
    assert resp.status_code == 401


def test_wrong_secret_is_rejected(client: TestClient) -> None:
    body = json.dumps(ALERT).encode()
    resp = client.post("/webhooks/siem", content=body, headers=signed_headers(body, secret="guess"))
    assert resp.status_code == 401


def test_replayed_old_request_is_rejected(client: TestClient) -> None:
    body = json.dumps(ALERT).encode()
    old = int(time.time()) - 3600
    resp = client.post("/webhooks/siem", content=body, headers=signed_headers(body, ts=old))
    assert resp.status_code == 401


def test_tampered_body_is_rejected(client: TestClient) -> None:
    body = json.dumps(ALERT).encode()
    headers = signed_headers(body)
    tampered = json.dumps({**ALERT, "tenant_id": "tenant-b"}).encode()
    assert client.post("/webhooks/siem", content=tampered, headers=headers).status_code == 401


def test_valid_webhook_creates_ticket(client: TestClient) -> None:
    body = json.dumps(ALERT).encode()
    resp = client.post("/webhooks/siem", content=body, headers=signed_headers(body))
    assert resp.status_code == 201
    assert "ticket_id" in resp.json()


def test_malformed_payload_is_rejected(client: TestClient) -> None:
    body = json.dumps({**ALERT, "tenant_id": "x' OR '1'='1"}).encode()
    resp = client.post("/webhooks/siem", content=body, headers=signed_headers(body))
    assert resp.status_code == 422
