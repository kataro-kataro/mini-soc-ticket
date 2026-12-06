"""감사 로그 (REQ-07, T-09).

stdout으로 JSON 한 줄씩 남긴다. Cloud Run에서는 Cloud Logging이 수집하고,
8단계에서 Google SecOps로 전달해 탐지 룰에 사용한다.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from .models import Identity

audit_logger = logging.getLogger("mini_soc_ticket.audit")


def audit(
    actor: Identity,
    action: str,
    target: str,
    before: Any = None,
    after: Any = None,
) -> None:
    record = {
        "log_type": "audit",
        "ts": datetime.now(timezone.utc).isoformat(),
        "actor": actor.user_id,
        "tenant_id": actor.tenant_id,
        "role": actor.role.value,
        "action": action,
        "target": target,
        "before": before,
        "after": after,
    }
    audit_logger.info(json.dumps(record, ensure_ascii=False, default=str))
