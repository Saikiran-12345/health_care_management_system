from datetime import datetime, timedelta
from app.services.base import BaseService
from app.models.audit import AuditLog
from app.models.user import User
from app.utils.helpers import parse_date
from sqlalchemy import or_

class AuditService(BaseService):
    """AuditService managing security trails and operations logging."""
    
    def log_action(self, user_id, action, module, record_id=None, description="", ip_address=None, user_agent=None):
        """Creates a security audit log row in a separate database transaction."""
        try:
            log = AuditLog(
                user_id=user_id,
                action=action,
                module=module,
                record_id=record_id,
                description=description,
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return log
        except Exception as e:
            self.rollback()
            self.logger.error(f"Failed to write audit log: {e}")
            return None

    def search_audit_logs_paginated(self, query=None, user_role=None, action=None, module=None, 
                                    date_from=None, date_to=None, page=1, per_page=20):
        """Queries and filters audit logs with page limits."""
        q = self.session.query(AuditLog).outerjoin(User)
        
        if action:
            q = q.filter(AuditLog.action == action.upper().strip())
        if module:
            q = q.filter(AuditLog.module == module.strip())
            
        if date_from:
            df = parse_date(date_from)
            if df:
                q = q.filter(AuditLog.created_at >= datetime.combine(df, datetime.min.time()))
        if date_to:
            dt = parse_date(date_to)
            if dt:
                q = q.filter(AuditLog.created_at <= datetime.combine(dt, datetime.max.time()))
                
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                AuditLog.description.ilike(clean_q),
                AuditLog.action.ilike(clean_q),
                AuditLog.module.ilike(clean_q),
                AuditLog.ip_address.ilike(clean_q),
                User.name.ilike(clean_q),
                User.email.ilike(clean_q)
            ))
            
        return q.order_by(AuditLog.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

    def prune_logs(self, retention_days=90):
        """Deletes audit logs older than the retention days threshold."""
        limit_date = datetime.utcnow() - timedelta(days=retention_days)
        try:
            deleted_count = self.session.query(AuditLog).filter(
                AuditLog.created_at < limit_date
            ).delete()
            self.commit()
            self.logger.info(f"Pruned {deleted_count} audit logs older than {retention_days} days.")
            return deleted_count
        except Exception as e:
            self.rollback()
            self.logger.error(f"Failed to prune audit logs: {e}")
            return 0
