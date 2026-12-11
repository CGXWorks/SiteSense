"""Audit trail helper writing structured events to `audit_events`."""
import json
from typing import Any, Optional
from sqlalchemy.orm import Session
from backend.models_db import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_id: Optional[int],
    entity_type: str,
    entity_id: Any,
    action: str,
    before_data: Optional[dict] = None,
    after_data: Optional[dict] = None,
) -> AuditEvent:
    """Append an AuditEvent row to the active SQLAlchemy session."""
    event_row = AuditEvent(
        actor_id=actor_id,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        before_json=json.dumps(before_data, default=str) if before_data is not None else None,
        after_json=json.dumps(after_data, default=str) if after_data is not None else None,
    )
    db.add(event_row)
    return event_row
