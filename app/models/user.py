import bcrypt
from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class User(BaseModel):
    """User Model representing application users and credentials."""
    __tablename__ = "users"
    
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    
    # Roles: Administrator, Doctor, Receptionist, Patient
    role = db.Column(db.String(30), nullable=False, default="Patient")
    
    # Status: Active, Inactive, Blocked
    status = db.Column(db.String(20), nullable=False, default="Active")
    
    # Security tracking
    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    
    # Doctors or Patients links if they exist
    doctor = relationship("Doctor", back_populates="user", uselist=False)
    patient = relationship("Patient", back_populates="user", uselist=False)
    sent_messages = relationship("Message", foreign_keys="[Message.sender_id]", back_populates="sender", cascade="all, delete-orphan")
    received_messages = relationship("Message", foreign_keys="[Message.recipient_id]", back_populates="recipient", cascade="all, delete-orphan")
    
    def __init__(self, name, email, password=None, role="Patient", status="Active"):
        self.name = name
        self.email = email.lower()
        self.role = role
        self.status = status
        if password:
            self.set_password(password)

    def set_password(self, password):
        """Hashes the password and stores it."""
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, password):
        """Verifies a password against the stored hash."""
        if not self.password_hash:
            return False
        try:
            return bcrypt.checkpw(password.encode("utf-8"), self.password_hash.encode("utf-8"))
        except Exception:
            return False

    def increment_failed_logins(self):
        """Tracks failed attempts and locks account if it exceeds 5."""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            self.status = "Blocked"
        self.save()

    def reset_failed_logins(self):
        """Resets the failed attempts counter on successful login."""
        self.failed_login_attempts = 0
        self.save()

    def is_active(self):
        """Returns True if the user is active."""
        return self.status == "Active"

    def is_admin(self):
        """Returns True if the user is an Administrator."""
        return self.role == "Administrator"

    def is_doctor(self):
        """Returns True if the user is a Doctor."""
        return self.role == "Doctor"

    def is_receptionist(self):
        """Returns True if the user is a Receptionist."""
        return self.role == "Receptionist"

    def is_patient(self):
        """Returns True if the user is a Patient."""
        return self.role == "Patient"

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
