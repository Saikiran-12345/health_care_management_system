from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Immunization(BaseModel):
    """Immunization Model tracking patient vaccination history."""
    __tablename__ = "immunizations"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    vaccine_name = db.Column(db.String(100), nullable=False, index=True)
    code = db.Column(db.String(30), nullable=False, index=True) # e.g. MMR, COVID-19, INFL
    date_administered = db.Column(db.Date, nullable=False, index=True)
    dosage = db.Column(db.String(30), nullable=True) # e.g., 0.5 mL, 1 dose
    batch_number = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Completed")
    notes = db.Column(db.Text, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="immunizations")

    def __init__(self, patient_id, vaccine_name, code, date_administered, dosage=None, batch_number=None, status="Completed", notes=None):
        self.patient_id = patient_id
        self.vaccine_name = vaccine_name.strip()
        self.code = code.upper().strip()
        self.date_administered = date_administered
        self.dosage = dosage
        self.batch_number = batch_number
        self.status = status
        self.notes = notes

    def __repr__(self):
        return f"<Immunization Patient:{self.patient_id} Vaccine:{self.code} Date:{self.date_administered}>"
