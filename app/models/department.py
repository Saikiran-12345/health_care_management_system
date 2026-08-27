from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Department(BaseModel):
    """Department Model representing hospital departments."""
    __tablename__ = "departments"
    
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Active")
    
    # Relationships
    doctors = relationship("Doctor", back_populates="department", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="department", cascade="all, delete-orphan")

    def __init__(self, name, code, description=None, status="Active"):
        self.name = name.strip()
        self.code = code.upper().strip()
        self.description = description
        self.status = status

    def deactivate(self):
        """Sets status to Inactive."""
        self.status = "Inactive"
        self.save()

    def activate(self):
        """Sets status to Active."""
        self.status = "Active"
        self.save()

    def __repr__(self):
        return f"<Department {self.code}: {self.name}>"
