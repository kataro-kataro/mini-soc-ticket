"""관리자 API (REQ-03, T-04)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ..auth import require_admin
from ..models import Identity

# 라우터 단위로 의존성을 걸어, 새 엔드포인트를 추가해도 관리자 검사가 빠지지 않게 한다.
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/whoami")
def whoami(ident: Annotated[Identity, Depends(require_admin)]) -> dict[str, str]:
    return {"user_id": ident.user_id, "tenant_id": ident.tenant_id, "role": ident.role.value}
