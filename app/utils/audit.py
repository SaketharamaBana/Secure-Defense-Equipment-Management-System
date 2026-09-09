from datetime import datetime
from app.db import db
from flask import session, request

def log_audit(action, resource, resource_id=None, metadata=None):
    """
    Log an action into the audit_logs collection.
    action: string describing the action (e.g. 'EQUIPMENT_CREATED', 'LOGIN')
    resource: the collection or logical resource type (e.g. 'equipment', 'users')
    resource_id: string ID of the affected resource
    metadata: dict with extra info
    """
    log_entry = {
        "user_email": session.get('user', 'system'),
        "user_role": session.get('role', 'system'),
        "action": action,
        "resource": resource,
        "resource_id": str(resource_id) if resource_id else None,
        "timestamp": datetime.utcnow(),
        "ip_address": request.remote_addr,
        "metadata": metadata or {}
    }
    db.audit_logs.insert_one(log_entry)
