from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class LabOrder(BaseModel):
    """LabOrder Model representing ordered clinical lab tests."""
    __tablename__ = "lab_orders"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    
    test_name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(30), nullable=False, index=True) # e.g. CBC, Lipid, HbA1c
    
    # Priority: Routine, Urgent, STAT
    priority = db.Column(db.String(20), nullable=False, default="Routine", index=True)
    # Status: Ordered, Sample Collected, In Laboratory, Completed, Cancelled
    status = db.Column(db.String(30), nullable=False, default="Ordered", index=True)
    instructions = db.Column(db.Text, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="lab_orders")
    doctor = relationship("Doctor", back_populates="lab_orders")
    results = relationship("LabResult", back_populates="lab_order", cascade="all, delete-orphan")

    def __init__(self, patient_id, doctor_id, test_name, code, priority="Routine", status="Ordered", instructions=None):
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.test_name = test_name.strip()
        self.code = code.upper().strip()
        self.priority = priority
        self.status = status
        self.instructions = instructions

    def complete_order(self):
        """Marks the lab order as completed."""
        self.status = "Completed"
        self.save()

    def __repr__(self):
        return f"<LabOrder Patient:{self.patient_id} Test:{self.code} Status:{self.status}>"
