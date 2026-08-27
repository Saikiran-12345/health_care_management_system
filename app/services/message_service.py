from app.services.base import BaseService
from app.models.message import Message
from app.models.user import User
from app.models.audit import AuditLog
from sqlalchemy import or_

class MessageService(BaseService):
    """MessageService managing internal clinic correspondence between users."""

    def get_inbox_messages(self, user_id, status=None):
        """Fetches incoming messages for a user."""
        q = self.session.query(Message).filter_by(recipient_id=user_id)
        if status:
            q = q.filter_by(status=status)
        else:
            q = q.filter(Message.status != "Deleted")
        return q.order_by(Message.id.desc()).all()

    def get_outbox_messages(self, user_id):
        """Fetches sent messages from a user."""
        return self.session.query(Message).filter(
            Message.sender_id == user_id,
            Message.status != "Deleted"
        ).order_by(Message.id.desc()).all()

    def get_unread_count(self, user_id):
        """Returns the count of unread inbox messages."""
        return self.session.query(Message).filter_by(
            recipient_id=user_id,
            status="Unread"
        ).count()

    def get_message_by_id(self, message_id):
        """Returns message record by ID."""
        return self.session.query(Message).filter_by(id=message_id).first()

    def send_message(self, sender_id, recipient_id, subject, body, user_id=None):
        """Sends an internal staff message."""
        subject = subject.strip()
        body = body.strip()
        
        if sender_id == recipient_id:
            return None, "You cannot send a message to yourself."
            
        if not subject or not body:
            return None, "Message subject and body content are required."
            
        rec = self.session.query(User).filter_by(id=recipient_id).first()
        if not rec:
            return None, "Recipient user account not found."

        message = Message(
            sender_id=sender_id,
            recipient_id=recipient_id,
            subject=subject,
            body=body,
            status="Unread"
        )
        self.add(message)
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id or sender_id,
            action="CREATE",
            module="Messages",
            record_id=message.id,
            description=f"Sent internal message ID {message.id} to recipient {rec.email}"
        )
        self.add(log)
        self.commit()

        return message, None

    def read_message(self, message_id, user_id):
        """Marks a message read if user is the recipient."""
        msg = self.get_message_by_id(message_id)
        if not msg:
            return None, "Message not found."
            
        if msg.recipient_id == user_id and msg.status == "Unread":
            msg.mark_read()
            self.commit()
            
        return msg, None

    def archive_message(self, message_id, user_id):
        """Archives a message record."""
        msg = self.get_message_by_id(message_id)
        if not msg:
            return False, "Message not found."
            
        if msg.recipient_id == user_id or msg.sender_id == user_id:
            msg.archive()
            self.commit()
            return True, None
        return False, "Unauthorized to archive this message."

    def delete_message(self, message_id, user_id):
        """Soft deletes a message record."""
        msg = self.get_message_by_id(message_id)
        if not msg:
            return False, "Message not found."
            
        if msg.recipient_id == user_id or msg.sender_id == user_id:
            msg.status = "Deleted"
            self.commit()
            return True, None
        return False, "Unauthorized to delete this message."
