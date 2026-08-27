from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Allergy(BaseModel):
    """Allergy Model tracking patient clinical allergies."""
    __tablename__ = "allergies"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Types: Drug, Food, Environmental, Other
    allergy_type = db.Column(db.String(50), nullable=False, index=True)
    substance = db.Column(db.String(100), nullable=False, index=True)
    
    # Severity: Mild, Moderate, Severe, Life-Threatening
    severity = db.Column(db.String(30), nullable=False, default="Moderate")
    reaction_details = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Active", index=True)

    # Relationships
    patient = relationship("Patient", back_populates="allergies")

    def __init__(self, patient_id, allergy_type, substance, severity, reaction_details=None, status="Active"):
        self.patient_id = patient_id
        self.allergy_type = allergy_type.strip()
        self.substance = substance.strip()
        self.severity = severity
        self.reaction_details = reaction_details
        self.status = status

    def deactivate(self):
        """Resolves/Deactivates the allergy."""
        self.status = "Inactive"
        self.save()

    def __repr__(self):
        return f"<Allergy Patient:{self.patient_id} Type:{self.allergy_type} Substance:{self.substance}>"
