"""증거 파일 저장 (REQ-08, T-06, T-07).

실습은 메모리 저장, 운영은 Cloud Storage. 버킷 보안 설정(공개 차단, 균일 접근)은
terraform/storage.tf 에서 강제한다.
"""

from __future__ import annotations

from typing import Protocol

# 선언된 Content-Type만 믿지 않고 파일 앞부분(매직 바이트)도 확인한다.
_MAGIC: dict[str, tuple[bytes, ...]] = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
}


def content_matches_type(content_type: str, head: bytes) -> bool:
    if content_type == "text/plain":
        # 텍스트는 매직 바이트가 없으므로 NUL 바이트가 없는지만 본다.
        return b"\x00" not in head
    signatures = _MAGIC.get(content_type)
    return signatures is not None and any(head.startswith(sig) for sig in signatures)


class EvidenceStorage(Protocol):
    def put(self, object_name: str, data: bytes, content_type: str) -> None: ...


class InMemoryEvidenceStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    def put(self, object_name: str, data: bytes, content_type: str) -> None:
        self.objects[object_name] = (data, content_type)
