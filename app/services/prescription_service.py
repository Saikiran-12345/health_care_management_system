from datetime import datetime, date, timedelta
from app.services.base import BaseService
from app.models.prescription import Prescription, PrescriptionItem
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.medicine import Medicine
from app.models.audit import AuditLog
from app.models.reminder import Reminder
from app.utils.helpers import parse_date, normalize_text
from sqlalchemy import or_

class PrescriptionService(BaseService):
    """PrescriptionService managing doctor prescriptions and prescription lines."""
    
    def create_prescription(self, patient_id, doctor_id, date_prescribed, items, notes=None,
                            ip_address=None, user_agent=None):
        """Creates a prescription header, adds items, and registers medication reminders."""
        patient = self.session.get(Patient, patient_id)
        if not patient or patient.status != "Active":
            return None, "Active Patient profile not found."
            
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor or doctor.status != "Active":
            return None, "Active Doctor profile not found."
            
        date_parsed = parse_date(date_prescribed) or date.today()
        if not items or len(items) == 0:
            return None, "Prescription must contain at least one medicine item."
            
        try:
            prescription = Prescription(
                patient_id=patient_id,
                doctor_id=doctor_id,
                date_prescribed=date_parsed,
                notes=notes
            )
            self.add(prescription)
            self.session.flush() # Flush to get prescription ID
            
            medication_names = []
            for item in items:
                medicine_id = int(item.get("medicine_id"))
                dosage = normalize_text(item.get("dosage"))
                frequency = normalize_text(item.get("frequency"))
                duration = int(item.get("duration", 1))
                instructions = normalize_text(item.get("instructions"))
                
                if not dosage or not frequency or duration <= 0:
                    raise ValueError("Invalid line item details (dosage, frequency, duration).")
                    
                medicine = self.session.get(Medicine, medicine_id)
                if not medicine or medicine.status != "Active":
                    raise ValueError(f"Selected medicine ID {medicine_id} is not active in the catalog.")
                    
                prescription_item = PrescriptionItem(
                    prescription_id=prescription.id,
                    medicine_id=medicine_id,
                    dosage=dosage,
                    frequency=frequency,
                    duration=duration,
                    instructions=instructions
                )
                self.add(prescription_item)
                medication_names.append(medicine.name)
                
            # Create a medication reminder for the patient starting today
            reminder_text = f"Take: " + ", ".join([f"{name}" for name in medication_names])
            reminder = Reminder(
                patient_id=patient_id,
                title="Prescription Medication Notice",
                trigger_time=datetime.combine(date_parsed, datetime.min.time()),
                description=f"{reminder_text}. Notes: {notes or ''}",
                reminder_type="Medication"
            )
            self.add(reminder)
            
            self.commit()
            
            # Audit log
            log = AuditLog(
                user_id=session_user_id() or doctor.user_id,
                action="CREATE",
                module="Prescriptions",
                record_id=prescription.id,
                description=f"Prescribed {len(items)} items for {patient.full_name} (Prescription ID: {prescription.id})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return prescription, None
            
        except ValueError as ve:
            self.rollback()
            return None, str(ve)
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating prescription: {str(e)}")
            return None, "An error occurred while registering the prescription."

    def update_prescription(self, prescription_id, date_prescribed, items, status="Active", notes=None,
                           ip_address=None, user_agent=None):
        """Updates prescription header and refreshes line items."""
        prescription = self.session.get(Prescription, prescription_id)
        if not prescription:
            return None, "Prescription not found."
            
        date_parsed = parse_date(date_prescribed) or prescription.date_prescribed
        if not items or len(items) == 0:
            return None, "Prescription must contain at least one medicine item."
            
        try:
            prescription.date_prescribed = date_parsed
            prescription.status = status
            prescription.notes = notes
            prescription.updated_at = datetime.utcnow()
            self.add(prescription)
            
            # Clear old items to avoid overlap
            self.session.query(PrescriptionItem).filter_by(prescription_id=prescription_id).delete()
            
            for item in items:
                medicine_id = int(item.get("medicine_id"))
                dosage = normalize_text(item.get("dosage"))
                frequency = normalize_text(item.get("frequency"))
                duration = int(item.get("duration", 1))
                instructions = normalize_text(item.get("instructions"))
                
                medicine = self.session.get(Medicine, medicine_id)
                if not medicine or medicine.status != "Active":
                    raise ValueError(f"Medicine ID {medicine_id} is not active.")
                    
                prescription_item = PrescriptionItem(
                    prescription_id=prescription.id,
                    medicine_id=medicine_id,
                    dosage=dosage,
                    frequency=frequency,
                    duration=duration,
                    instructions=instructions
                )
                self.add(prescription_item)
                
            self.commit()
            
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE",
                module="Prescriptions",
                record_id=prescription.id,
                description=f"Updated prescription items for ID {prescription.id}. Status: {status}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return prescription, None
            
        except ValueError as ve:
            self.rollback()
            return None, str(ve)
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating prescription: {str(e)}")
            return None, "An error occurred while updating the prescription."

    def search_prescriptions_paginated(self, query=None, patient_id=None, doctor_id=None, status=None,
                                       page=1, per_page=20):
        """Searches prescriptions with multi-value criteria filters."""
        q = self.session.query(Prescription).join(Patient).join(Doctor)
        
        if patient_id:
            q = q.filter(Prescription.patient_id == int(patient_id))
        if doctor_id:
            q = q.filter(Prescription.doctor_id == int(doctor_id))
        if status:
            q = q.filter(Prescription.status == status)
            
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q),
                Patient.patient_code.ilike(clean_q),
                Doctor.name.ilike(clean_q)
            ))
            
        return q.order_by(Prescription.date_prescribed.desc(), Prescription.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
