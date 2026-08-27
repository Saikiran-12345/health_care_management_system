from app.services.base import BaseService
from app.models.notification import Notification
from datetime import datetime

class NotificationService(BaseService):
    """NotificationService managing in-app notifications and alerts."""
    
    def send_notification(self, user_id, title, message, notification_type="Info", link=None):
        """Creates and logs a new in-app notification for a user."""
        try:
            notif = Notification(
                user_id=user_id,
                title=title,
                message=message,
                notification_type=notification_type,
                link=link
            )
            self.add(notif)
            self.commit()
            return notif, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error sending notification: {e}")
            return None, str(e)

    def get_user_notifications_paginated(self, user_id, status=None, page=1, per_page=20):
        """Retrieves paginated notifications feed for a user."""
        q = self.session.query(Notification).filter_by(user_id=user_id)
        if status:
            q = q.filter_by(status=status)
        return q.order_by(Notification.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

    def mark_read(self, notification_id, user_id):
        """Marks a specific notification as read."""
        notif = self.session.get(Notification, notification_id)
        if notif and notif.user_id == user_id:
            try:
                notif.mark_as_read()
                return True
            except Exception:
                pass
        return False

    def mark_all_read(self, user_id):
        """Marks all unread notifications for a user as read."""
        try:
            unread = self.session.query(Notification).filter_by(user_id=user_id, status="Unread").all()
            for n in unread:
                n.status = "Read"
                n.updated_at = datetime.utcnow()
                self.add(n)
            self.commit()
            return True
        except Exception as e:
            self.rollback()
            self.logger.error(f"Failed to clear notifications for user {user_id}: {e}")
            return False
