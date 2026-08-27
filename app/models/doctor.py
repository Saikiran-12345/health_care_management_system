from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
import json

class Doctor(BaseModel):
    """Doctor Model representing medical staff, their qualifications, schedules, and relations."""
    __tablename__ = "doctors"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False)
    license_reference = db.Column(db.String(50), unique=True, nullable=False)
    
    # Status: Active, Inactive
    status = db.Column(db.String(20), nullable=False, default="Active")
    
    # Store availability hours as JSON string. Example:
    # {"Monday": ["09:00-12:00", "14:00-17:00"], "Tuesday": ["09:00-13:00"]}
    availability_schedule = db.Column(db.Text, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="doctor")
    department = relationship("Department", back_populates="doctors")
    appointments = relationship("Appointment", back_populates="doctor")
    health_records = relationship("HealthRecord", back_populates="doctor")
    prescriptions = relationship("Prescription", back_populates="doctor")
    shifts = relationship("DoctorShift", back_populates="doctor", cascade="all, delete-orphan")
    leaves = relationship("DoctorLeave", back_populates="doctor", cascade="all, delete-orphan")
    lab_orders = relationship("LabOrder", back_populates="doctor", cascade="all, delete-orphan")

    def __init__(self, name, email, phone, specialization, department_id, license_reference, 
                 status="Active", availability=None, user_id=None):
        self.name = name.strip()
        self.email = email.lower().strip()
        self.phone = phone.strip()
        self.specialization = specialization.strip()
        self.department_id = department_id
        self.license_reference = license_reference.strip()
        self.status = status
        self.user_id = user_id
        if availability:
            self.set_availability(availability)
        else:
            self.availability_schedule = json.dumps({})

    def get_availability(self):
        """Loads and returns the availability schedule dict."""
        if not self.availability_schedule:
            return {}
        try:
            return json.loads(self.availability_schedule)
        except Exception:
            return {}

    def set_availability(self, availability_dict):
        """Dumps availability schedule to JSON string."""
        self.availability_schedule = json.dumps(availability_dict)

    def is_available_on(self, day_of_week):
        """Checks if doctor is scheduled to work on a specific day of the week."""
        sched = self.get_availability()
        return day_of_week in sched and len(sched[day_of_week]) > 0

    def deactivate(self):
        """Sets doctor status to Inactive."""
        self.status = "Inactive"
        self.save()

    def activate(self):
        """Sets doctor status to Active."""
        self.status = "Active"
        self.save()

    def __repr__(self):
        return f"<Doctor {self.name} - {self.specialization}>"
