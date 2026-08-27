from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class DoctorLeave(BaseModel):
    """DoctorLeave Model tracking planned staff leaves and blockouts."""
    __tablename__ = "doctor_leaves"
    
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False, index=True)
    reason = db.Column(db.String(255), nullable=True)
    
    # Status: Pending, Approved, Rejected, Cancelled
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)

    # Relationships
    doctor = relationship("Doctor", back_populates="leaves")

    def __init__(self, doctor_id, start_date, end_date, reason=None, status="Pending"):
        self.doctor_id = doctor_id
        self.start_date = start_date
        self.end_date = end_date
        self.reason = reason
        self.status = status

    def approve(self):
        """Approves the leave request."""
        self.status = "Approved"
        self.save()

    def reject(self):
        """Rejects the leave request."""
        self.status = "Rejected"
        self.save()

    def __repr__(self):
        return f"<DoctorLeave Doctor:{self.doctor_id} Range:{self.start_date} to {self.end_date} Status:{self.status}>"
