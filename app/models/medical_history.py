from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class MedicalHistory(BaseModel):
    """MedicalHistory Model storing past and current patient conditions.
    
    SAFETY COMPLIANCE NOTE:
    This is for tracking historical and active conditions entered by users.
    No automated clinical diagnosis or disease prediction is performed by this system.
    """
    __tablename__ = "medical_histories"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    condition_name = db.Column(db.String(150), nullable=False, index=True)
    diagnosed_date = db.Column(db.Date, nullable=False)
    resolution_date = db.Column(db.Date, nullable=True)
    
    # Status: Active, Resolved, Historical
    status = db.Column(db.String(30), nullable=False, default="Active", index=True)
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    
    # Relationships
    patient = relationship("Patient", back_populates="medical_histories")
    recorded_by = relationship("User")

    def __init__(self, patient_id, condition_name, diagnosed_date, status="Active", 
                 resolution_date=None, recorded_by_id=None, notes=None):
        self.patient_id = patient_id
        self.condition_name = condition_name.strip()
        self.diagnosed_date = diagnosed_date
        self.status = status
        self.resolution_date = resolution_date
        self.recorded_by_id = recorded_by_id
        self.notes = notes

    def resolve(self, resolution_date=None):
        """Marks the condition as Resolved and sets the resolution date."""
        self.status = "Resolved"
        self.resolution_date = resolution_date or db.func.current_date()
        self.save()

    def mark_historical(self):
        """Marks the condition as Historical."""
        self.status = "Historical"
        self.save()

    def __repr__(self):
        return f"<MedicalHistory {self.id} Patient:{self.patient_id} Condition:{self.condition_name} Status:{self.status}>"
