from __future__ import annotations

from datetime import UTC, datetime

from tamilocr_backend.domain.entities.audit import AuditEntryEntity
from tamilocr_backend.domain.repositories.audit_repository import AuditEntryRepository
from tamilocr_backend.domain.services.event_bus import DomainEvent, EventBus
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)

AUDIT_EVENTS = {
    'DatasetCreated',
    'DatasetUpdated',
    'DatasetDeleted',
    'ModelCreated',
    'ModelUpdated',
    'ModelDeleted',
    'ContentDocumentCreated',
    'ContentDocumentUpdated',
    'ContentDocumentDeleted',
    'OrganizationCreated',
    'OrganizationUpdated',
    'OrganizationDeleted',
    'KnowledgeSourceCreated',
    'KnowledgeSourceDeleted',
    'UserRegistered',
    'UserLogin',
}


def register_audit_subscribers(event_bus: EventBus, audit_repo: AuditEntryRepository) -> None:
    def _record(event: DomainEvent) -> None:
        import asyncio

        payload = event.payload
        entry = AuditEntryEntity(
            event_type=event.event_type,
            aggregate_type=event.event_type.replace('Created', '').replace('Updated', '').replace('Deleted', ''),
            aggregate_id=event.aggregate_id or payload.get('id', ''),
            actor_id=payload.get('actor_id', payload.get('owner_id', payload.get('user_id'))),
            action=_resolve_action(event.event_type),
            changes=payload.get('changes', {}),
            ip_address=payload.get('ip_address'),
            user_agent=payload.get('user_agent'),
            created_at=datetime.now(UTC),
        )
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(audit_repo.create(entry))
            else:
                loop.run_until_complete(audit_repo.create(entry))
        except RuntimeError:
            asyncio.run(audit_repo.create(entry))
        except Exception:
            logger.exception('Failed to record audit entry', event_type=event.event_type)

    for event_type in AUDIT_EVENTS:
        event_bus.subscribe(event_type, _record)

    logger.info('Audit subscribers registered', event_count=len(AUDIT_EVENTS))


def _resolve_action(event_type: str) -> str:
    if event_type.endswith('Created'):
        return 'create'
    if event_type.endswith('Updated'):
        return 'update'
    if event_type.endswith('Deleted'):
        return 'delete'
    if event_type == 'UserRegistered':
        return 'register'
    if event_type == 'UserLogin':
        return 'login'
    return event_type
