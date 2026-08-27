from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class DoctorShift(BaseModel):
    """DoctorShift Model tracking specific weekday work windows."""
    __tablename__ = "doctor_shifts"
    
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Weekday: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday
    weekday = db.Column(db.String(20), nullable=False, index=True)
    start_time = db.Column(db.String(10), nullable=False) # e.g. "09:00"
    end_time = db.Column(db.String(10), nullable=False) # e.g. "17:00"
    status = db.Column(db.String(20), nullable=False, default="Active", index=True)

    # Relationships
    doctor = relationship("Doctor", back_populates="shifts")

    def __init__(self, doctor_id, weekday, start_time, end_time, status="Active"):
        self.doctor_id = doctor_id
        self.weekday = weekday.strip()
        self.start_time = start_time.strip()
        self.end_time = end_time.strip()
        self.status = status

    def deactivate(self):
        """Disables the shift window."""
        self.status = "Inactive"
        self.save()

    def __repr__(self):
        return f"<DoctorShift Doctor:{self.doctor_id} Day:{self.weekday} Time:{self.start_time}-{self.end_time}>"
