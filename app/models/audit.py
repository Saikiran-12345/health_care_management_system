from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class AuditLog(BaseModel):
    """AuditLog Model logging administrative and database actions for security audits."""
    __tablename__ = "audit_logs"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # Actions: LOGIN, LOGOUT, CREATE, UPDATE, DELETE, IMPORT, EXPORT, BACKUP, RESTORE, SETTINGS
    action = db.Column(db.String(50), nullable=False, index=True)
    module = db.Column(db.String(50), nullable=False, index=True)  # Patients, Vitals, Users, Pipelines, etc.
    record_id = db.Column(db.Integer, nullable=True)
    
    description = db.Column(db.Text, nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)  # Supports IPv4 and IPv6
    user_agent = db.Column(db.String(255), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")

    def __init__(self, user_id, action, module, record_id=None, description="", ip_address=None, user_agent=None):
        self.user_id = user_id
        self.action = action.upper().strip()
        self.module = module.strip()
        self.record_id = record_id
        self.description = description.strip()
        self.ip_address = ip_address
        self.user_agent = user_agent

    def __repr__(self):
        return f"<AuditLog {self.id} Action:{self.action} User:{self.user_id} Module:{self.module}>"
