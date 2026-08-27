from app.services.base import BaseService
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.models.health_record import HealthRecord
from app.models.medicine import Medicine
from sqlalchemy import or_

class SearchService(BaseService):
    """SearchService implementing a multi-entity global lookup search system."""
    
    def search_all_entities(self, query_term, limit=10):
        """Searches patients, doctors, appointments, and consult logs for matching strings."""
        if not query_term or len(query_term.strip()) < 2:
            return {
                "patients": [],
                "doctors": [],
                "appointments": [],
                "health_records": [],
                "query": query_term or ""
            }
            
        clean_q = f"%{query_term.strip()}%"
        
        # Search Patients
        patients = self.session.query(Patient).filter(
            or_(
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q),
                Patient.patient_code.ilike(clean_q),
                Patient.phone.ilike(clean_q),
                Patient.email.ilike(clean_q)
            )
        ).limit(limit).all()
        
        # Search Doctors
        doctors = self.session.query(Doctor).filter(
            or_(
                Doctor.name.ilike(clean_q),
                Doctor.email.ilike(clean_q),
                Doctor.specialization.ilike(clean_q),
                Doctor.license_reference.ilike(clean_q)
            )
        ).limit(limit).all()
        
        # Search Appointments
        appointments = self.session.query(Appointment).join(Patient).filter(
            or_(
                Appointment.reason.ilike(clean_q),
                Appointment.time_slot.ilike(clean_q),
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q)
            )
        ).limit(limit).all()
        
        # Search Health Records
        health_records = self.session.query(HealthRecord).join(Patient).filter(
            or_(
                HealthRecord.symptoms.ilike(clean_q),
                HealthRecord.observations.ilike(clean_q),
                HealthRecord.treatment_notes.ilike(clean_q),
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q)
            )
        ).limit(limit).all()
        
        return {
            "patients": [p.to_dict() for p in patients],
            "doctors": [d.to_dict() for d in doctors],
            "appointments": [{
                "id": a.id,
                "patient_name": a.patient.full_name,
                "doctor_name": a.doctor.name,
                "date": a.appointment_date.isoformat(),
                "time_slot": a.time_slot,
                "reason": a.reason,
                "status": a.status
            } for a in appointments],
            "health_records": [{
                "id": hr.id,
                "patient_name": hr.patient.full_name,
                "doctor_name": hr.doctor.name,
                "visit_date": hr.visit_date.isoformat(),
                "symptoms": hr.symptoms,
                "observations": hr.observations
            } for hr in health_records],
            "query": query_term
        }
