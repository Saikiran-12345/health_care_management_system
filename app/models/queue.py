from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
from datetime import datetime

class QueueEntry(BaseModel):
    """QueueEntry Model representing patient waitlists and triage prioritizations."""
    __tablename__ = "clinic_queue"
    
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    
    arrival_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    consultation_start_time = db.Column(db.DateTime, nullable=True)
    discharge_time = db.Column(db.DateTime, nullable=True)
    
    # Triage: Normal, Urgent, Emergent
    triage_priority = db.Column(db.String(20), nullable=False, default="Normal", index=True)
    # Status: Waiting, Triaged, In Consultation, Discharged, Left Without Being Seen
    status = db.Column(db.String(30), nullable=False, default="Waiting", index=True)
    notes = db.Column(db.Text, nullable=True)

    # Relationships
    appointment = relationship("Appointment")
    patient = relationship("Patient", back_populates="queue_entries")

    def __init__(self, patient_id, appointment_id=None, triage_priority="Normal", status="Waiting", notes=None, arrival_time=None):
        self.patient_id = patient_id
        self.appointment_id = appointment_id
        self.triage_priority = triage_priority
        self.status = status
        self.notes = notes
        self.arrival_time = arrival_time or datetime.utcnow()

    def start_consultation(self):
        """Moves patient from waitlist into the consulting room."""
        self.status = "In Consultation"
        self.consultation_start_time = datetime.utcnow()
        self.save()

    def discharge(self):
        """Concludes patient visit and discharges them."""
        self.status = "Discharged"
        self.discharge_time = datetime.utcnow()
        self.save()

    def __repr__(self):
        return f"<QueueEntry Patient:{self.patient_id} Priority:{self.triage_priority} Status:{self.status}>"
