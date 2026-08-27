from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Appointment(BaseModel):
    """Appointment Model representing scheduled doctor visits."""
    __tablename__ = "appointments"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False)  # Example: "09:00-09:30"
    reason = db.Column(db.String(255), nullable=False)
    
    # Statuses: Scheduled, Confirmed, Completed, Cancelled, No-show
    status = db.Column(db.String(20), nullable=False, default="Scheduled", index=True)
    notes = db.Column(db.Text, nullable=True)
    rescheduled_counter = db.Column(db.Integer, nullable=False, default=0)
    
    # Relationships
    patient = relationship("Patient", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
    department = relationship("Department", back_populates="appointments")
    health_record = relationship("HealthRecord", back_populates="appointment", uselist=False)
    claims = relationship("InsuranceClaim", back_populates="appointment", cascade="all, delete-orphan")

    def __init__(self, patient_id, doctor_id, department_id, appointment_date, time_slot, reason,
                 status="Scheduled", notes=None, rescheduled_counter=0):
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.department_id = department_id
        self.appointment_date = appointment_date
        self.time_slot = time_slot
        self.reason = reason.strip()
        self.status = status
        self.notes = notes
        self.rescheduled_counter = rescheduled_counter

    def reschedule(self, new_date, new_time_slot):
        """Reschedules the appointment to a new date and time slot, increments counter."""
        self.appointment_date = new_date
        self.time_slot = new_time_slot
        self.rescheduled_counter += 1
        self.status = "Scheduled"
        self.save()

    def confirm(self):
        """Confirms the appointment."""
        self.status = "Confirmed"
        self.save()

    def complete(self):
        """Completes the appointment."""
        self.status = "Completed"
        self.save()

    def cancel(self, reason_note=None):
        """Cancels the appointment and appends optional reasons."""
        self.status = "Cancelled"
        if reason_note:
            self.notes = f"{self.notes or ''}\n[Cancellation Reason]: {reason_note}".strip()
        self.save()

    def mark_no_show(self):
        """Marks the patient as a no-show."""
        self.status = "No-show"
        self.save()

    def __repr__(self):
        return f"<Appointment {self.id} Patient:{self.patient_id} Doctor:{self.doctor_id} Status:{self.status}>"
