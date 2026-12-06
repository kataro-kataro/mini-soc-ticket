"""애플리케이션 설정.

모든 비밀값은 환경 변수로 주입한다 (REQ: 하드코딩 금지, T-11).
Cloud Run에서는 Secret Manager 값을 환경 변수로 마운트한다.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MST_", extra="ignore")

    # REQ-02: Webhook HMAC 서명 키. 기본값을 두지 않아 누락 시 기동 자체가 실패한다.
    webhook_secret: SecretStr
    webhook_max_skew_seconds: int = 300

    # REQ-08: 업로드 제한
    max_upload_bytes: int = 20 * 1024 * 1024
    allowed_upload_types: frozenset[str] = frozenset(
        {"application/pdf", "image/png", "image/jpeg", "text/plain"}
    )

    # 실습 전용 정적 토큰 (JSON). 운영에서는 OIDC 검증기로 교체한다 (ADR-0001).
    # 예: {"tok-a": {"user_id": "alice", "tenant_id": "tenant-a", "role": "analyst"}}
    lab_tokens_json: SecretStr = Field(default=SecretStr("{}"))


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
