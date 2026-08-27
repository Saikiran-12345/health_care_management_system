from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Medicine(BaseModel):
    """Medicine Model representing pharmacy items available for prescriptions."""
    __tablename__ = "medicines"
    
    medicine_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    generic_name = db.Column(db.String(150), nullable=False)
    dosage_description = db.Column(db.String(100), nullable=False)  # e.g., "500mg", "10ml", "100mcg"
    form = db.Column(db.String(50), nullable=False)  # Tablet, Capsule, Liquid, Injection, Inhaler, Ointment
    status = db.Column(db.String(20), nullable=False, default="Active")
    notes = db.Column(db.Text, nullable=True)
    
    # Relationships
    prescription_items = relationship("PrescriptionItem", back_populates="medicine", cascade="all, delete-orphan")

    def __init__(self, medicine_code, name, generic_name, dosage_description, form, status="Active", notes=None):
        self.medicine_code = medicine_code.upper().strip()
        self.name = name.strip()
        self.generic_name = generic_name.strip()
        self.dosage_description = dosage_description.strip()
        self.form = form.strip()
        self.status = status
        self.notes = notes

    def deactivate(self):
        """Sets medicine status to Inactive."""
        self.status = "Inactive"
        self.save()

    def activate(self):
        """Sets medicine status to Active."""
        self.status = "Active"
        self.save()

    def __repr__(self):
        return f"<Medicine {self.medicine_code}: {self.name} ({self.dosage_description})>"
