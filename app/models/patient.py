from datetime import date
from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class Patient(BaseModel):
    """Patient Model containing demographics and operational relationships."""
    __tablename__ = "patients"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    patient_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.Text, nullable=True)
    
    # Emergency contact details
    emergency_contact_name = db.Column(db.String(100), nullable=True)
    emergency_contact_phone = db.Column(db.String(20), nullable=True)
    emergency_contact_relationship = db.Column(db.String(50), nullable=True)
    
    blood_group = db.Column(db.String(10), nullable=True)
    
    # Status: Active, Deactivated
    status = db.Column(db.String(20), nullable=False, default="Active")
    
    # Relationships
    user = relationship("User", back_populates="patient")
    appointments = relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")
    health_records = relationship("HealthRecord", back_populates="patient", cascade="all, delete-orphan")
    vitals = relationship("VitalRecord", back_populates="patient", cascade="all, delete-orphan")
    medical_histories = relationship("MedicalHistory", back_populates="patient", cascade="all, delete-orphan")
    prescriptions = relationship("Prescription", back_populates="patient", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="patient", cascade="all, delete-orphan")
    allergies = relationship("Allergy", back_populates="patient", cascade="all, delete-orphan")
    immunizations = relationship("Immunization", back_populates="patient", cascade="all, delete-orphan")
    lab_orders = relationship("LabOrder", back_populates="patient", cascade="all, delete-orphan")
    queue_entries = relationship("QueueEntry", back_populates="patient", cascade="all, delete-orphan")
    insurance_policies = relationship("InsurancePolicy", back_populates="patient", cascade="all, delete-orphan")

    def __init__(self, first_name, last_name, dob, gender, phone, email=None, address=None,
                 emergency_name=None, emergency_phone=None, emergency_rel=None, blood_group=None,
                 status="Active", user_id=None):
        self.first_name = first_name.strip()
        self.last_name = last_name.strip()
        self.dob = dob
        self.gender = gender
        self.phone = phone.strip()
        self.email = email.lower().strip() if email else None
        self.address = address
        self.emergency_contact_name = emergency_name
        self.emergency_contact_phone = emergency_phone
        self.emergency_contact_relationship = emergency_rel
        self.blood_group = blood_group
        self.status = status
        self.user_id = user_id
        # Will be auto-assigned if not present, but we generate it during create in service
        self.patient_code = "TEMP"

    @property
    def full_name(self):
        """Returns the full name of the patient."""
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        """Computes current age in years based on DOB."""
        today = date.today()
        return today.year - self.dob.year - ((today.month, today.day) < (self.dob.month, self.dob.day))

    def generate_patient_code(self):
        """Generates a unique patient code if not set."""
        if not self.patient_code or self.patient_code == "TEMP":
            # Generate temporary unique code based on primary key or timestamp
            # In service layer we assign a nice sequence, e.g., P-10001
            pass

    def deactivate(self):
        """Sets patient status to Deactivated."""
        self.status = "Deactivated"
        self.save()

    def activate(self):
        """Sets patient status to Active."""
        self.status = "Active"
        self.save()

    def __repr__(self):
        return f"<Patient {self.patient_code}: {self.full_name}>"
