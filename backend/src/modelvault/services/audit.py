from typing import Any

from sqlalchemy.orm import Session

from modelvault.models import AuditEvent, User


def record_audit(
    session: Session,
    actor: User | None,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor.id if actor else None,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    )
    session.add(event)
    return event
