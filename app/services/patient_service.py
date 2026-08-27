from datetime import datetime, date
from app.services.base import BaseService
from app.models.patient import Patient
from app.models.audit import AuditLog
from app.utils.helpers import parse_date, validate_email, validate_phone, normalize_text
from sqlalchemy import or_

class PatientService(BaseService):
    """PatientService managing core CRUD operations for patient records."""
    
    def generate_next_patient_code(self):
        """Generates a sequential unique patient code like P-10001."""
        last_patient = self.session.query(Patient).order_by(Patient.id.desc()).first()
        if not last_patient or last_patient.patient_code == "TEMP":
            return "P-10001"
            
        code = last_patient.patient_code
        if code.startswith("P-"):
            try:
                num = int(code.split("-")[1])
                return f"P-{num + 1}"
            except (IndexError, ValueError):
                pass
        return f"P-{10000 + last_patient.id + 1}"

    def create_patient(self, first_name, last_name, dob, gender, phone, email=None, address=None,
                       emergency_name=None, emergency_phone=None, emergency_rel=None, blood_group=None,
                       user_id=None, ip_address=None, user_agent=None):
        """Creates a Patient record with custom validations and sequence codes."""
        first_name = normalize_text(first_name)
        last_name = normalize_text(last_name)
        phone = phone.strip()
        email = email.lower().strip() if email else None
        
        # Validation checks
        if not first_name or not last_name:
            return None, "First and last name are required."
            
        dob_parsed = parse_date(dob)
        if not dob_parsed:
            return None, "Invalid date of birth format."
            
        if dob_parsed > date.today():
            return None, "Date of birth cannot be in the future."
            
        if email and not validate_email(email):
            return None, "Invalid email address format."
            
        if phone and phone != "Not Provided" and not validate_phone(phone):
            return None, "Invalid phone number format."
            
        try:
            patient = Patient(
                first_name=first_name,
                last_name=last_name,
                dob=dob_parsed,
                gender=gender,
                phone=phone,
                email=email,
                address=address,
                emergency_name=emergency_name,
                emergency_phone=emergency_phone,
                emergency_rel=emergency_rel,
                blood_group=blood_group,
                user_id=user_id
            )
            patient.patient_code = self.generate_next_patient_code()
            
            self.add(patient)
            self.commit()
            
            # Log action
            log = AuditLog(
                user_id=session_user_id() or user_id,
                action="CREATE",
                module="Patients",
                record_id=patient.id,
                description=f"Created patient {patient.full_name} ({patient.patient_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return patient, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating patient: {str(e)}")
            return None, "An error occurred while creating patient."

    def update_patient(self, patient_id, first_name, last_name, dob, gender, phone, email=None, address=None,
                       emergency_name=None, emergency_phone=None, emergency_rel=None, blood_group=None,
                       ip_address=None, user_agent=None):
        """Updates patient record details."""
        patient = self.session.get(Patient, patient_id)
        if not patient:
            return None, "Patient not found."
            
        first_name = normalize_text(first_name)
        last_name = normalize_text(last_name)
        phone = phone.strip()
        email = email.lower().strip() if email else None
        
        # Validations
        if not first_name or not last_name:
            return None, "First and last name are required."
            
        dob_parsed = parse_date(dob)
        if not dob_parsed:
            return None, "Invalid date of birth format."
            
        if email and not validate_email(email):
            return None, "Invalid email address format."
            
        try:
            patient.first_name = first_name
            patient.last_name = last_name
            patient.dob = dob_parsed
            patient.gender = gender
            patient.phone = phone
            patient.email = email
            patient.address = address
            patient.emergency_contact_name = emergency_name
            patient.emergency_contact_phone = emergency_phone
            patient.emergency_contact_relationship = emergency_rel
            patient.blood_group = blood_group
            patient.updated_at = datetime.utcnow()
            
            self.add(patient)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE",
                module="Patients",
                record_id=patient.id,
                description=f"Updated patient {patient.full_name} ({patient.patient_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return patient, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating patient: {str(e)}")
            return None, "An error occurred while updating patient."

    def deactivate_patient(self, patient_id, ip_address=None, user_agent=None):
        """Soft deactivates a patient profile."""
        patient = self.session.get(Patient, patient_id)
        if not patient:
            return False, "Patient not found."
        try:
            patient.status = "Deactivated"
            patient.updated_at = datetime.utcnow()
            self.add(patient)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="DEACTIVATE",
                module="Patients",
                record_id=patient.id,
                description=f"Deactivated patient profile: {patient.full_name} ({patient.patient_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error deactivating patient: {e}")
            return False, "An error occurred."

    def activate_patient(self, patient_id, ip_address=None, user_agent=None):
        """Re-activates a patient profile."""
        patient = self.session.get(Patient, patient_id)
        if not patient:
            return False, "Patient not found."
        try:
            patient.status = "Active"
            patient.updated_at = datetime.utcnow()
            self.add(patient)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="ACTIVATE",
                module="Patients",
                record_id=patient.id,
                description=f"Reactivated patient profile: {patient.full_name} ({patient.patient_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error activating patient: {e}")
            return False, "An error occurred."

    def get_patient_history(self, patient_id):
        """Compiles chronological timeline data for a patient's medical history card."""
        patient = self.session.get(Patient, patient_id)
        if not patient:
            return []
            
        timeline = []
        
        # Add Appointments
        for appt in patient.appointments:
            timeline.append({
                "date": appt.appointment_date,
                "type": "Appointment",
                "label": f"Appointment with Dr. {appt.doctor.name}",
                "detail": f"Reason: {appt.reason}. Status: {appt.status}",
                "entity_id": appt.id
            })
            
        # Add Health Records
        for record in patient.health_records:
            timeline.append({
                "date": record.visit_date,
                "type": "HealthRecord",
                "label": f"Clinical Consultation - Dr. {record.doctor.name}",
                "detail": f"Symptoms: {record.symptoms}. Observations: {record.observations}",
                "entity_id": record.id
            })
            
        # Add Vitals
        for vital in patient.vitals:
            timeline.append({
                "date": vital.recorded_date.date() if isinstance(vital.recorded_date, datetime) else vital.recorded_date,
                "type": "Vital",
                "label": f"Vitals Logged - {vital.measurement_type}",
                "detail": f"Value: {vital.value} {vital.unit} ({vital.status})",
                "entity_id": vital.id
            })
            
        # Add Conditions
        for cond in patient.medical_histories:
            timeline.append({
                "date": cond.diagnosed_date,
                "type": "Condition",
                "label": f"Medical Condition Logged: {cond.condition_name}",
                "detail": f"Status: {cond.status}. Notes: {cond.notes or ''}",
                "entity_id": cond.id
            })
            
        # Add Prescriptions
        for rx in patient.prescriptions:
            items_str = ", ".join([f"{item.medicine.name} ({item.dosage})" for item in rx.items])
            timeline.append({
                "date": rx.date_prescribed,
                "type": "Prescription",
                "label": f"Prescription Written by Dr. {rx.doctor.name}",
                "detail": f"Medicines: {items_str}. Status: {rx.status}",
                "entity_id": rx.id
            })
            
        # Sort history: newest first
        timeline.sort(key=lambda x: x["date"], reverse=True)
        return timeline

    def search_patients_paginated(self, query=None, status=None, page=1, per_page=20):
        """Searches patients with query term (name, code, phone, email) and paginate."""
        q = self.session.query(Patient)
        
        if status:
            q = q.filter(Patient.status == status)
            
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q),
                Patient.patient_code.ilike(clean_q),
                Patient.phone.ilike(clean_q),
                Patient.email.ilike(clean_q)
            ))
            
        return q.order_by(Patient.patient_code.asc()).paginate(page=page, per_page=per_page, error_out=False)


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
