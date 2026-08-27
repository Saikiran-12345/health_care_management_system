from datetime import datetime, date
from app.services.base import BaseService
from app.models.health_record import HealthRecord
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.audit import AuditLog
from app.models.reminder import Reminder
from app.utils.helpers import parse_date, normalize_text
from sqlalchemy import or_

class HealthRecordService(BaseService):
    """HealthRecordService managing EHR consult records, ensuring safety boundaries."""
    
    def create_health_record(self, patient_id, doctor_id, appointment_id, visit_date, symptoms, observations,
                             treatment_notes, recorded_by_id, follow_up_date=None, ip_address=None, user_agent=None):
        """Logs a consultation note, completes the linked appointment, and setups follow-ups."""
        symptoms = normalize_text(symptoms)
        observations = normalize_text(observations)
        treatment_notes = normalize_text(treatment_notes)
        
        if not symptoms or not observations or not treatment_notes:
            return None, "Symptoms, observations, and treatment notes are required."
            
        patient = self.session.get(Patient, patient_id)
        if not patient or patient.status != "Active":
            return None, "Active Patient profile not found."
            
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor or doctor.status != "Active":
            return None, "Active Doctor profile not found."
            
        visit_date_parsed = parse_date(visit_date)
        if not visit_date_parsed:
            return None, "Invalid visit date format."
            
        follow_up_parsed = parse_date(follow_up_date) if follow_up_date else None
        if follow_up_parsed and follow_up_parsed <= visit_date_parsed:
            return None, "Follow-up date must be after the visit date."
            
        try:
            record = HealthRecord(
                patient_id=patient_id,
                doctor_id=doctor_id,
                appointment_id=appointment_id,
                visit_date=visit_date_parsed,
                symptoms=symptoms,
                observations=observations,
                treatment_notes=treatment_notes,
                recorded_by_id=recorded_by_id,
                follow_up_date=follow_up_parsed
            )
            self.add(record)
            
            # Automatically update the linked appointment to 'Completed'
            if appointment_id:
                appointment = self.session.get(Appointment, appointment_id)
                if appointment and appointment.status in ["Scheduled", "Confirmed"]:
                    appointment.status = "Completed"
                    appointment.updated_at = datetime.utcnow()
                    self.add(appointment)
                    
            # If follow-up date is set, automatically create a patient reminder
            if follow_up_parsed:
                reminder_time = datetime.combine(follow_up_parsed, datetime.min.time())
                reminder = Reminder(
                    patient_id=patient_id,
                    title=f"Clinical Follow-up with Dr. {doctor.name}",
                    trigger_time=reminder_time,
                    description=f"Scheduled follow-up visit based on notes from {visit_date_parsed}.",
                    reminder_type="FollowUp"
                )
                self.add(reminder)
                
            self.commit() # Commit changes to database
            
            # Log audit
            log = AuditLog(
                user_id=recorded_by_id,
                action="CREATE",
                module="HealthRecords",
                record_id=record.id,
                description=f"Created clinical consult note {record.id} for {patient.full_name} by Dr. {doctor.name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return record, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating health record: {str(e)}")
            return None, "An error occurred while saving the clinical consultation."

    def update_health_record(self, record_id, symptoms, observations, treatment_notes, follow_up_date=None,
                             ip_address=None, user_agent=None):
        """Updates an existing health record consult log."""
        record = self.session.get(HealthRecord, record_id)
        if not record:
            return None, "Health record not found."
            
        symptoms = normalize_text(symptoms)
        observations = normalize_text(observations)
        treatment_notes = normalize_text(treatment_notes)
        
        if not symptoms or not observations or not treatment_notes:
            return None, "Symptoms, observations, and treatment notes are required."
            
        follow_up_parsed = parse_date(follow_up_date) if follow_up_date else None
        if follow_up_parsed and follow_up_parsed <= record.visit_date:
            return None, "Follow-up date must be after the visit date."
            
        try:
            record.symptoms = symptoms
            record.observations = observations
            record.treatment_notes = treatment_notes
            record.follow_up_date = follow_up_parsed
            record.updated_at = datetime.utcnow()
            
            self.add(record)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE",
                module="HealthRecords",
                record_id=record.id,
                description=f"Updated clinical consult note {record.id} for patient ID {record.patient_id}.",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return record, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating health record: {str(e)}")
            return None, "An error occurred while updating the clinical consultation."

    def search_health_records_paginated(self, query=None, patient_id=None, doctor_id=None, date_from=None, 
                                        date_to=None, page=1, per_page=20):
        """Search and filter consultation records."""
        q = self.session.query(HealthRecord).join(Patient).join(Doctor)
        
        if patient_id:
            q = q.filter(HealthRecord.patient_id == int(patient_id))
        if doctor_id:
            q = q.filter(HealthRecord.doctor_id == int(doctor_id))
            
        if date_from:
            date_from_parsed = parse_date(date_from)
            if date_from_parsed:
                q = q.filter(HealthRecord.visit_date >= date_from_parsed)
        if date_to:
            date_to_parsed = parse_date(date_to)
            if date_to_parsed:
                q = q.filter(HealthRecord.visit_date <= date_to_parsed)
                
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q),
                Patient.patient_code.ilike(clean_q),
                Doctor.name.ilike(clean_q),
                HealthRecord.symptoms.ilike(clean_q),
                HealthRecord.observations.ilike(clean_q)
            ))
            
        return q.order_by(HealthRecord.visit_date.desc(), HealthRecord.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
