import re
from datetime import datetime
from app.utils.helpers import parse_date, parse_datetime, validate_email, validate_phone
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.medicine import Medicine
import logging

logger = logging.getLogger(__name__)

class Validator:
    """Validator class implementing robust checks for incoming pipeline rows."""
    
    def __init__(self, db_session):
        self.session = db_session

    def validate_patient(self, row):
        """Validates patient record structure and inputs."""
        errors = []
        
        # Check required fields
        required = ["first_name", "last_name", "dob", "gender", "phone"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # Validate names
        if row.get("first_name") and len(str(row["first_name"]).strip()) < 2:
            errors.append("First name must be at least 2 characters.")
            
        if row.get("last_name") and len(str(row["last_name"]).strip()) < 2:
            errors.append("Last name must be at least 2 characters.")
            
        # Validate DOB
        dob = row.get("dob")
        if dob:
            parsed_dob = parse_date(str(dob))
            if not parsed_dob:
                errors.append(f"Invalid date of birth format: '{dob}'")
            elif parsed_dob > datetime.utcnow().date():
                errors.append("Date of birth cannot be in the future.")
                
        # Validate Gender
        gender = row.get("gender")
        if gender and str(gender).strip() not in ["Male", "Female", "Other", "Not Specified"]:
            errors.append(f"Invalid gender option: '{gender}'")
            
        # Validate Email
        email = row.get("email")
        if email and str(email).strip() != "" and not validate_email(str(email)):
            errors.append(f"Invalid email address: '{email}'")
            
        # Validate Phone
        phone = row.get("phone")
        if phone and not validate_phone(str(phone)):
            errors.append(f"Invalid phone format: '{phone}'")
            
        return len(errors) == 0, errors

    def validate_appointment(self, row):
        """Validates appointment record columns and verifies doctor/patient references."""
        errors = []
        
        # Required fields
        required = ["patient_code", "doctor_license", "appointment_date", "time_slot", "reason"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # References check
        pat_code = row.get("patient_code")
        if pat_code:
            pat = self.session.query(Patient).filter_by(patient_code=str(pat_code).strip()).first()
            if not pat:
                errors.append(f"Patient reference code not found: '{pat_code}'")
                
        doc_lic = row.get("doctor_license")
        if doc_lic:
            doc = self.session.query(Doctor).filter_by(license_reference=str(doc_lic).strip()).first()
            if not doc:
                errors.append(f"Doctor license reference not found: '{doc_lic}'")
                
        # Date check
        appt_date = row.get("appointment_date")
        if appt_date:
            parsed_date = parse_date(str(appt_date))
            if not parsed_date:
                errors.append(f"Invalid appointment date format: '{appt_date}'")
            elif parsed_date < datetime.utcnow().date():
                errors.append("Appointment date cannot be in the past.")
                
        # Status check if present
        status = row.get("status")
        valid_statuses = ["Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"]
        if status and str(status).strip() not in valid_statuses:
            errors.append(f"Invalid appointment status: '{status}'")
            
        return len(errors) == 0, errors

    def validate_vital(self, row):
        """Validates vital measurement entries and physical value bounds."""
        errors = []
        
        # Required fields
        required = ["patient_code", "measurement_type", "value", "unit", "recorded_date"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # References check
        pat_code = row.get("patient_code")
        if pat_code:
            pat = self.session.query(Patient).filter_by(patient_code=str(pat_code).strip()).first()
            if not pat:
                errors.append(f"Patient reference code not found: '{pat_code}'")
                
        # Value check
        val = row.get("value")
        if val is not None:
            try:
                float_val = float(val)
                if float_val <= 0:
                    errors.append(f"Vital value must be greater than zero: '{val}'")
            except (ValueError, TypeError):
                errors.append(f"Vital value must be numeric: '{val}'")
                
        # Date check
        rec_date = row.get("recorded_date")
        if rec_date:
            parsed_dt = parse_datetime(str(rec_date))
            if not parsed_dt:
                errors.append(f"Invalid recorded datetime format: '{rec_date}'")
                
        # Measurement type check
        m_type = row.get("measurement_type")
        valid_types = ["Height", "Weight", "Temperature", "SystolicBP", "DiastolicBP", "HeartRate", "BloodGlucose"]
        if m_type and str(m_type).strip() not in valid_types:
            errors.append(f"Invalid measurement type: '{m_type}'. Expected one of: {', '.join(valid_types)}")
            
        return len(errors) == 0, errors

    def validate_health_record(self, row):
        """Validates health record visit notes."""
        errors = []
        
        required = ["patient_code", "doctor_license", "visit_date", "symptoms", "observations", "treatment_notes"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # References check
        pat_code = row.get("patient_code")
        if pat_code:
            pat = self.session.query(Patient).filter_by(patient_code=str(pat_code).strip()).first()
            if not pat:
                errors.append(f"Patient code not found: '{pat_code}'")
                
        doc_lic = row.get("doctor_license")
        if doc_lic:
            doc = self.session.query(Doctor).filter_by(license_reference=str(doc_lic).strip()).first()
            if not doc:
                errors.append(f"Doctor license reference not found: '{doc_lic}'")
                
        # Date check
        v_date = row.get("visit_date")
        if v_date:
            parsed_date = parse_date(str(v_date))
            if not parsed_date:
                errors.append(f"Invalid visit date format: '{v_date}'")
                
        return len(errors) == 0, errors

    def validate_prescription(self, row):
        """Validates prescription header and inline medicine items."""
        errors = []
        
        required = ["patient_code", "doctor_license", "date_prescribed", "medicine_code", "dosage", "frequency", "duration"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # Reference check
        pat_code = row.get("patient_code")
        if pat_code:
            pat = self.session.query(Patient).filter_by(patient_code=str(pat_code).strip()).first()
            if not pat:
                errors.append(f"Patient code not found: '{pat_code}'")
                
        doc_lic = row.get("doctor_license")
        if doc_lic:
            doc = self.session.query(Doctor).filter_by(license_reference=str(doc_lic).strip()).first()
            if not doc:
                errors.append(f"Doctor license reference not found: '{doc_lic}'")
                
        med_code = row.get("medicine_code")
        if med_code:
            med = self.session.query(Medicine).filter_by(medicine_code=str(med_code).upper().strip()).first()
            if not med:
                errors.append(f"Medicine code not found: '{med_code}'")
                
        # Numeric checks
        duration = row.get("duration")
        if duration is not None:
            try:
                int_dur = int(duration)
                if int_dur <= 0:
                    errors.append(f"Prescription duration must be greater than zero: '{duration}'")
            except (ValueError, TypeError):
                errors.append(f"Prescription duration must be an integer: '{duration}'")
                
        return len(errors) == 0, errors

    def validate_lab_result(self, row):
        """Validates incoming lab result parameters and checks order references."""
        errors = []
        required = ["lab_order_id", "parameter_name", "value", "unit"]
        for field in required:
            if row.get(field) is None or str(row.get(field)).strip() == "":
                errors.append(f"Missing required field: '{field}'")
                
        # Lab Order reference check
        order_id = row.get("lab_order_id")
        if order_id:
            try:
                from app.models.lab_order import LabOrder
                order = self.session.query(LabOrder).filter_by(id=int(order_id)).first()
                if not order:
                    errors.append(f"Lab order ID reference not found: '{order_id}'")
            except (ValueError, TypeError):
                errors.append(f"Invalid lab order ID format: '{order_id}'")
                
        # Value check
        val = row.get("value")
        if val is not None:
            try:
                float(val)
            except (ValueError, TypeError):
                errors.append(f"Lab result value must be numeric: '{val}'")
                
        return len(errors) == 0, errors

    def validate_allergy(self, row):
        """Validates patient allergy log parameters and checks patient codes."""
        errors = []
        required = ["patient_code", "allergy_type", "substance", "severity"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # References check
        pat_code = row.get("patient_code")
        if pat_code:
            pat = self.session.query(Patient).filter_by(patient_code=str(pat_code).strip()).first()
            if not pat:
                errors.append(f"Patient reference code not found: '{pat_code}'")
                
        # Enum checks
        severity = row.get("severity")
        if severity and str(severity).strip() not in ["Mild", "Moderate", "Severe", "Life-Threatening"]:
            errors.append(f"Invalid allergy severity level: '{severity}'")
            
        a_type = row.get("allergy_type")
        if a_type and str(a_type).strip() not in ["Drug", "Food", "Environmental", "Other"]:
            errors.append(f"Invalid allergy category: '{a_type}'")
            
        return len(errors) == 0, errors

    def validate_doctor_shift(self, row):
        """Validates doctor work shift windows and checks license numbers."""
        errors = []
        required = ["doctor_license", "weekday", "start_time", "end_time"]
        for field in required:
            if not row.get(field):
                errors.append(f"Missing required field: '{field}'")
                
        # Doctor reference check
        doc_lic = row.get("doctor_license")
        if doc_lic:
            doc = self.session.query(Doctor).filter_by(license_reference=str(doc_lic).strip()).first()
            if not doc:
                errors.append(f"Doctor license reference not found: '{doc_lic}'")
                
        # Weekday check
        day = row.get("weekday")
        valid_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        if day and str(day).strip().title() not in valid_days:
            errors.append(f"Invalid shift weekday: '{day}'")
            
        # Time format check (e.g. 09:00 or 9:00)
        time_re = re.compile(r"^\d{1,2}:\d{2}$")
        start = row.get("start_time")
        if start and not time_re.match(str(start).strip()):
            errors.append(f"Invalid start time format (expected HH:MM): '{start}'")
            
        end = row.get("end_time")
        if end and not time_re.match(str(end).strip()):
            errors.append(f"Invalid end time format (expected HH:MM): '{end}'")
            
        return len(errors) == 0, errors
