from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
from app.utils.interactions_data import PRELOADED_INTERACTIONS

class DrugInteraction(BaseModel):
    """DrugInteraction Model storing drug-to-drug warnings."""
    __tablename__ = "drug_interactions"
    
    medicine_a_id = db.Column(db.Integer, db.ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False, index=True)
    medicine_b_id = db.Column(db.Integer, db.ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Severity levels: Contraindicated, Major, Moderate, Minor
    severity = db.Column(db.String(30), nullable=False, default="Major", index=True)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Active")

    # Relationships
    medicine_a = relationship("Medicine", foreign_keys=[medicine_a_id])
    medicine_b = relationship("Medicine", foreign_keys=[medicine_b_id])

    def __init__(self, medicine_a_id, medicine_b_id, severity, description, status="Active"):
        self.medicine_a_id = medicine_a_id
        self.medicine_b_id = medicine_b_id
        self.severity = severity
        self.description = description
        self.status = status

    def __repr__(self):
        return f"<DrugInteraction Severity:{self.severity} A:{self.medicine_a_id} B:{self.medicine_b_id}>"

    @staticmethod
    def get_preloaded_interactions():
        """Returns standard drug-to-drug interaction templates mapped by generic codes."""
        return PRELOADED_INTERACTIONS
