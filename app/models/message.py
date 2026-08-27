from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
from datetime import datetime

class Message(BaseModel):
    """Message Model representing internal message exchange between clinic users."""
    __tablename__ = "internal_messages"
    
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    subject = db.Column(db.String(150), nullable=False)
    body = db.Column(db.Text, nullable=False)
    read_at = db.Column(db.DateTime, nullable=True, index=True)
    status = db.Column(db.String(20), nullable=False, default="Unread", index=True) # Unread, Read, Archived, Deleted

    # Relationships
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
    recipient = relationship("User", foreign_keys=[recipient_id], back_populates="received_messages")

    def __init__(self, sender_id, recipient_id, subject, body, status="Unread", read_at=None):
        self.sender_id = sender_id
        self.recipient_id = recipient_id
        self.subject = subject.strip()
        self.body = body.strip()
        self.status = status
        self.read_at = read_at

    def mark_read(self):
        """Marks the message as read with timestamp."""
        self.status = "Read"
        self.read_at = datetime.utcnow()
        self.save()

    def archive(self):
        """Archives the message."""
        self.status = "Archived"
        self.save()

    def __repr__(self):
        return f"<Message From:{self.sender_id} To:{self.recipient_id} Subject:{self.subject[:20]} Status:{self.status}>"
