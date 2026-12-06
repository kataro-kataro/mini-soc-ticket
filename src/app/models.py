"""도메인 모델."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class Role(str, Enum):
    ANALYST = "analyst"
    ADMIN = "admin"


class Identity(BaseModel):
    """인증이 끝난 요청자. 인가 판단은 항상 이 객체를 기준으로 한다."""

    user_id: str
    tenant_id: str
    role: Role


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


class Ticket(BaseModel):
    id: str
    tenant_id: str
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    evidence: list[str] = Field(default_factory=list)


class StatusUpdate(BaseModel):
    status: TicketStatus


class SiemAlert(BaseModel):
    """Webhook 입력 스키마 (T-05: 스키마로 입력 형태를 강제)."""

    tenant_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9-]+$")
    rule_name: str = Field(min_length=1, max_length=200)
    severity: str = Field(pattern=r"^(low|medium|high|critical)$")
    summary: str = Field(default="", max_length=4000)
