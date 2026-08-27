from datetime import datetime
from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Reminder(BaseModel):
    """Reminder Model representing scheduled alerts for patient events or follow-ups."""
    __tablename__ = "reminders"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    trigger_time = db.Column(db.DateTime, nullable=False, index=True)
    
    # Types: Appointment, FollowUp, Medication, Pipeline, Administrative
    reminder_type = db.Column(db.String(50), nullable=False, default="FollowUp", index=True)
    
    # Status: Pending, Completed, Overdue, Dismissed
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    
    # Relationships
    patient = relationship("Patient", back_populates="reminders")

    def __init__(self, patient_id, title, trigger_time, description=None, reminder_type="FollowUp", status="Pending"):
        self.patient_id = patient_id
        self.title = title.strip()
        self.description = description
        self.trigger_time = trigger_time
        self.reminder_type = reminder_type
        self.status = status

    def complete(self):
        """Marks the reminder as completed."""
        self.status = "Completed"
        self.save()

    def dismiss(self):
        """Marks the reminder as dismissed."""
        self.status = "Dismissed"
        self.save()

    def check_and_update_overdue(self):
        """Checks if the trigger time has passed and updates status if still pending."""
        if self.status == "Pending" and self.trigger_time < datetime.utcnow():
            self.status = "Overdue"
            self.save()
            return True
        return False

    def __repr__(self):
        return f"<Reminder {self.id} Patient:{self.patient_id} Time:{self.trigger_time} Status:{self.status}>"
