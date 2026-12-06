"""T-06 / REQ-08: 업로드 유형·크기 제한."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import bearer


def _upload(client: TestClient, token: str, ticket_id: str, name: str, data: bytes, ctype: str):  # type: ignore[no-untyped-def]
    return client.post(
        f"/tickets/{ticket_id}/evidence",
        files={"file": (name, data, ctype)},
        headers=bearer(token),
    )


def test_allowed_pdf_upload(client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str) -> None:
    resp = _upload(client, token_tenant_a, ticket_id_tenant_a, "r.pdf", b"%PDF-1.7\n...", "application/pdf")
    assert resp.status_code == 201
    # 저장 경로에 사용자 파일명이 들어가지 않아야 한다
    assert "r.pdf" not in resp.json()["object"]


def test_script_upload_is_rejected(client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str) -> None:
    resp = _upload(client, token_tenant_a, ticket_id_tenant_a, "shell.php", b"<?php system($_GET['c']);", "application/x-php")
    assert resp.status_code == 415


def test_spoofed_content_type_is_rejected(client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str) -> None:
    # PNG라고 주장하지만 실제 내용은 실행 파일
    resp = _upload(client, token_tenant_a, ticket_id_tenant_a, "x.png", b"MZ\x90\x00binary", "image/png")
    assert resp.status_code == 415


def test_oversized_upload_is_rejected(client: TestClient, token_tenant_a: str, ticket_id_tenant_a: str) -> None:
    big = b"a" * 2048  # 테스트 설정의 상한은 1024 bytes
    resp = _upload(client, token_tenant_a, ticket_id_tenant_a, "big.txt", big, "text/plain")
    assert resp.status_code == 413


def test_upload_to_other_tenant_ticket_is_forbidden(
    client: TestClient, token_tenant_a: str, ticket_id_tenant_b: str
) -> None:
    resp = _upload(client, token_tenant_a, ticket_id_tenant_b, "r.pdf", b"%PDF-1.7", "application/pdf")
    assert resp.status_code == 403
