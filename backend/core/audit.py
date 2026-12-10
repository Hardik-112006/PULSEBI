from core.models import AuditLog


def log_audit_event(user, action: str, entity: str, entity_id: str = '', metadata: dict | None = None, request=None):
    """Record an audit log entry with optional client IP extraction."""
    ip_address = None
    if request is not None:
        forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        ip_address = forwarded_for.split(',')[0].strip() if forwarded_for else request.META.get('REMOTE_ADDR')

    return AuditLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else '',
        metadata=metadata or {},
        ip_address=ip_address,
    )
