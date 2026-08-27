from datetime import datetime
from app.services.base import BaseService
from app.models.doctor import Doctor
from app.models.audit import AuditLog
from app.utils.helpers import validate_email, validate_phone, normalize_text
from sqlalchemy import or_
import json

class DoctorService(BaseService):
    """DoctorService managing CRUD operations and scheduling for doctors."""
    
    def create_doctor(self, name, email, phone, specialization, department_id, license_reference,
                      status="Active", availability=None, user_id=None, ip_address=None, user_agent=None):
        """Registers a new Doctor profile in the database."""
        name = normalize_text(name)
        email = email.lower().strip()
        phone = phone.strip()
        specialization = normalize_text(specialization)
        license_reference = license_reference.upper().strip()
        
        if not name or not email or not phone or not specialization or not license_reference:
            return None, "All fields are required."
            
        if not validate_email(email):
            return None, "Invalid email format."
            
        if not validate_phone(phone):
            return None, "Invalid phone number format."
            
        # Check license uniqueness
        existing_license = self.session.query(Doctor).filter_by(license_reference=license_reference).first()
        if existing_license:
            return None, f"License reference '{license_reference}' is already registered."
            
        # Check email uniqueness
        existing_email = self.session.query(Doctor).filter_by(email=email).first()
        if existing_email:
            return None, f"Email '{email}' is already registered to a doctor."
            
        try:
            doctor = Doctor(
                name=name,
                email=email,
                phone=phone,
                specialization=specialization,
                department_id=department_id,
                license_reference=license_reference,
                status=status,
                availability=availability,
                user_id=user_id
            )
            self.add(doctor)
            self.commit()
            
            # Audit log
            log = AuditLog(
                user_id=session_user_id() or user_id,
                action="CREATE",
                module="Doctors",
                record_id=doctor.id,
                description=f"Registered doctor profile for Dr. {doctor.name} (License: {doctor.license_reference})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return doctor, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating doctor: {str(e)}")
            return None, "An error occurred while registering the doctor profile."

    def update_doctor(self, doctor_id, name, email, phone, specialization, department_id, license_reference,
                      status="Active", availability=None, ip_address=None, user_agent=None):
        """Updates an existing doctor profile."""
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor:
            return None, "Doctor not found."
            
        name = normalize_text(name)
        email = email.lower().strip()
        phone = phone.strip()
        specialization = normalize_text(specialization)
        license_reference = license_reference.upper().strip()
        
        if not name or not email or not phone or not specialization or not license_reference:
            return None, "All fields are required."
            
        # Check license uniqueness excluding current
        existing_license = self.session.query(Doctor).filter(
            Doctor.license_reference == license_reference,
            Doctor.id != doctor_id
        ).first()
        if existing_license:
            return None, f"License reference '{license_reference}' is registered to another doctor."
            
        try:
            doctor.name = name
            doctor.email = email
            doctor.phone = phone
            doctor.specialization = specialization
            doctor.department_id = department_id
            doctor.license_reference = license_reference
            doctor.status = status
            if availability is not None:
                doctor.set_availability(availability)
            doctor.updated_at = datetime.utcnow()
            
            self.add(doctor)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE",
                module="Doctors",
                record_id=doctor.id,
                description=f"Updated doctor profile for Dr. {doctor.name} ({doctor.license_reference})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return doctor, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating doctor: {str(e)}")
            return None, "An error occurred while updating the doctor profile."

    def deactivate_doctor(self, doctor_id, ip_address=None, user_agent=None):
        """Soft deactivates doctor profile."""
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor:
            return False, "Doctor not found."
        try:
            doctor.status = "Inactive"
            doctor.updated_at = datetime.utcnow()
            self.add(doctor)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="DEACTIVATE",
                module="Doctors",
                record_id=doctor.id,
                description=f"Deactivated doctor profile: Dr. {doctor.name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error deactivating doctor: {e}")
            return False, "An error occurred."

    def activate_doctor(self, doctor_id, ip_address=None, user_agent=None):
        """Activates doctor profile."""
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor:
            return False, "Doctor not found."
        try:
            doctor.status = "Active"
            doctor.updated_at = datetime.utcnow()
            self.add(doctor)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="ACTIVATE",
                module="Doctors",
                record_id=doctor.id,
                description=f"Reactivated doctor profile: Dr. {doctor.name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error activating doctor: {e}")
            return False, "An error occurred."

    def search_doctors_paginated(self, query=None, department_id=None, status=None, page=1, per_page=20):
        """Searches doctors based on keyword and department filters."""
        q = self.session.query(Doctor)
        
        if status:
            q = q.filter(Doctor.status == status)
            
        if department_id:
            q = q.filter(Doctor.department_id == int(department_id))
            
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Doctor.name.ilike(clean_q),
                Doctor.email.ilike(clean_q),
                Doctor.specialization.ilike(clean_q),
                Doctor.license_reference.ilike(clean_q)
            ))
            
        return q.order_by(Doctor.name.asc()).paginate(page=page, per_page=per_page, error_out=False)


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
