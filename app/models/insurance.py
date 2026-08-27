from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class InsurancePolicy(BaseModel):
    """InsurancePolicy Model representing patient coverage details."""
    __tablename__ = "insurance_policies"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_name = db.Column(db.String(100), nullable=False, index=True)
    policy_number = db.Column(db.String(50), nullable=False, index=True)
    coverage_details = db.Column(db.Text, nullable=True)
    expiry_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="Active", index=True)

    # Relationships
    patient = relationship("Patient", back_populates="insurance_policies")
    claims = relationship("InsuranceClaim", back_populates="policy", cascade="all, delete-orphan")

    def __init__(self, patient_id, provider_name, policy_number, expiry_date, coverage_details=None, status="Active"):
        self.patient_id = patient_id
        self.provider_name = provider_name.strip()
        self.policy_number = policy_number.strip()
        self.expiry_date = expiry_date
        self.coverage_details = coverage_details
        self.status = status

    def deactivate(self):
        """Cancels/Deactivates the insurance policy coverage."""
        self.status = "Inactive"
        self.save()

    def __repr__(self):
        return f"<InsurancePolicy Patient:{self.patient_id} Provider:{self.provider_name} No:{self.policy_number}>"


class InsuranceClaim(BaseModel):
    """InsuranceClaim Model representing claim invoices submitted for appointments."""
    __tablename__ = "insurance_claims"
    
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False, index=True)
    policy_id = db.Column(db.Integer, db.ForeignKey("insurance_policies.id", ondelete="CASCADE"), nullable=False, index=True)
    
    amount_billed = db.Column(db.Float, nullable=False)
    amount_approved = db.Column(db.Float, nullable=False, default=0.0)
    
    # Status: Pending, Approved, Denied, Appealed
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    notes = db.Column(db.Text, nullable=True)

    # Relationships
    appointment = relationship("Appointment", back_populates="claims")
    policy = relationship("InsurancePolicy", back_populates="claims")

    def __init__(self, appointment_id, policy_id, amount_billed, amount_approved=0.0, status="Pending", notes=None):
        self.appointment_id = appointment_id
        self.policy_id = policy_id
        self.amount_billed = amount_billed
        self.amount_approved = amount_approved
        self.status = status
        self.notes = notes

    def approve(self, amount):
        """Approves the claim with set amount."""
        self.status = "Approved"
        self.amount_approved = amount
        self.save()

    def deny(self, reason):
        """Denies the claim with reason notes."""
        self.status = "Denied"
        self.notes = f"Denied: {reason}"
        self.save()

    def __repr__(self):
        return f"<InsuranceClaim Policy:{self.policy_id} Billed:{self.amount_billed} Approved:{self.amount_approved} Status:{self.status}>"
