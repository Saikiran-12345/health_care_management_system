from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Prescription(BaseModel):
    """Prescription Model representing a prescription header.
    
    SAFETY COMPLIANCE NOTE:
    The system does NOT automate prescriptions. Prescriptions must be written and
    verified manually by authorized clinical doctors.
    """
    __tablename__ = "prescriptions"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    date_prescribed = db.Column(db.Date, nullable=False, index=True)
    
    # Status: Active, Completed, Cancelled
    status = db.Column(db.String(20), nullable=False, default="Active", index=True)
    notes = db.Column(db.Text, nullable=True)
    
    # Relationships
    patient = relationship("Patient", back_populates="prescriptions")
    doctor = relationship("Doctor", back_populates="prescriptions")
    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")

    def __init__(self, patient_id, doctor_id, date_prescribed, status="Active", notes=None):
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.date_prescribed = date_prescribed
        self.status = status
        self.notes = notes

    def complete(self):
        """Sets status to Completed."""
        self.status = "Completed"
        self.save()

    def cancel(self):
        """Sets status to Cancelled."""
        self.status = "Cancelled"
        self.save()

    def __repr__(self):
        return f"<Prescription {self.id} Patient:{self.patient_id} Doctor:{self.doctor_id} Status:{self.status}>"


class PrescriptionItem(BaseModel):
    """PrescriptionItem Model representing a single line item of a prescription."""
    __tablename__ = "prescription_items"
    
    prescription_id = db.Column(db.Integer, db.ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False)
    
    dosage = db.Column(db.String(100), nullable=False)        # e.g., "1 tablet", "5ml"
    frequency = db.Column(db.String(100), nullable=False)     # e.g., "Twice a day", "Every 8 hours"
    duration = db.Column(db.Integer, nullable=False)           # Duration in days
    instructions = db.Column(db.Text, nullable=True)           # e.g., "Take after meals"
    
    # Relationships
    prescription = relationship("Prescription", back_populates="items")
    medicine = relationship("Medicine", back_populates="prescription_items")

    def __init__(self, prescription_id, medicine_id, dosage, frequency, duration, instructions=None):
        self.prescription_id = prescription_id
        self.medicine_id = medicine_id
        self.dosage = dosage.strip()
        self.frequency = frequency.strip()
        self.duration = int(duration)
        self.instructions = instructions

    def __repr__(self):
        return f"<PrescriptionItem {self.id} Prescription:{self.prescription_id} Medicine:{self.medicine_id}>"
