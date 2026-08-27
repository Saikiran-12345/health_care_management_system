from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class HealthRecord(BaseModel):
    """HealthRecord Model representing clinical notes from patient visits.
    
    SAFETY COMPLIANCE NOTE:
    This module is strictly a record log. The application does not perform automated
    medical diagnoses, recommend medications, or make clinical decisions. All clinical
    information stored herein must be entered manually by authorized practitioners.
    """
    __tablename__ = "health_records"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    
    visit_date = db.Column(db.Date, nullable=False, index=True)
    symptoms = db.Column(db.Text, nullable=False)
    observations = db.Column(db.Text, nullable=False)
    treatment_notes = db.Column(db.Text, nullable=False)
    follow_up_date = db.Column(db.Date, nullable=True)
    
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="health_records")
    doctor = relationship("Doctor", back_populates="health_records")
    appointment = relationship("Appointment", back_populates="health_record")
    recorded_by = relationship("User")

    def __init__(self, patient_id, doctor_id, appointment_id, visit_date, symptoms, observations,
                 treatment_notes, recorded_by_id, follow_up_date=None):
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.appointment_id = appointment_id
        self.visit_date = visit_date
        self.symptoms = symptoms.strip()
        self.observations = observations.strip()
        self.treatment_notes = treatment_notes.strip()
        self.recorded_by_id = recorded_by_id
        self.follow_up_date = follow_up_date

    def __repr__(self):
        return f"<HealthRecord {self.id} Patient:{self.patient_id} Doctor:{self.doctor_id} Date:{self.visit_date}>"
