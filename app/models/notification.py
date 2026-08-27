from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Notification(BaseModel):
    """Notification Model representing in-app message alerts for users."""
    __tablename__ = "notifications"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    
    # Types: Info, Warning, Error, Alert
    notification_type = db.Column(db.String(30), nullable=False, default="Info", index=True)
    
    # Status: Unread, Read
    status = db.Column(db.String(20), nullable=False, default="Unread", index=True)
    link = db.Column(db.String(255), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="notifications")

    def __init__(self, user_id, title, message, notification_type="Info", status="Unread", link=None):
        self.user_id = user_id
        self.title = title.strip()
        self.message = message.strip()
        self.notification_type = notification_type
        self.status = status
        self.link = link

    def mark_as_read(self):
        """Marks the notification as read."""
        self.status = "Read"
        self.save()

    def mark_as_unread(self):
        """Marks the notification as unread."""
        self.status = "Unread"
        self.save()

    def __repr__(self):
        return f"<Notification {self.id} User:{self.user_id} Status:{self.status}>"
