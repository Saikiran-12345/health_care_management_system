from datetime import datetime
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.medicine import Medicine
from app.utils.helpers import parse_date, parse_datetime
import logging

logger = logging.getLogger(__name__)

class Transformer:
    """Transformer class implementing field mappings and metric conversions for database loading."""
    
    def __init__(self, db_session):
        self.session = db_session

    def transform_patient(self, cleaned_row):
        """Maps cleaned patient row to DB attributes."""
        # Simple copy, parses string dates back into date objects
        trans = cleaned_row.copy()
        if trans.get("dob") and isinstance(trans["dob"], str):
            trans["dob"] = parse_date(trans["dob"])
        return trans

    def transform_appointment(self, cleaned_row):
        """Maps codes to internal IDs for appointments."""
        trans = cleaned_row.copy()
        
        # Resolve patient ID
        pat_code = str(trans.get("patient_code")).strip()
        pat = self.session.query(Patient).filter_by(patient_code=pat_code).first()
        trans["patient_id"] = pat.id if pat else None
        
        # Resolve doctor ID and department ID
        doc_lic = str(trans.get("doctor_license")).strip()
        doc = self.session.query(Doctor).filter_by(license_reference=doc_lic).first()
        trans["doctor_id"] = doc.id if doc else None
        trans["department_id"] = doc.department_id if doc else None
        
        if trans.get("appointment_date") and isinstance(trans["appointment_date"], str):
            trans["appointment_date"] = parse_date(trans["appointment_date"])
            
        return trans

    def transform_vital(self, cleaned_row):
        """Standardizes vital measurements and applies metric conversions."""
        trans = cleaned_row.copy()
        
        # Resolve patient ID
        pat_code = str(trans.get("patient_code")).strip()
        pat = self.session.query(Patient).filter_by(patient_code=pat_code).first()
        trans["patient_id"] = pat.id if pat else None
        
        if trans.get("recorded_date") and isinstance(trans["recorded_date"], str):
            trans["recorded_date"] = parse_datetime(trans["recorded_date"])
            
        # Metric Conversions: e.g. Fahrenheit to Celsius for Temp
        m_type = trans.get("measurement_type")
        val = trans.get("value")
        unit = trans.get("unit")
        
        if m_type == "Temperature" and val is not None and unit:
            clean_unit = str(unit).strip().upper()
            if "F" in clean_unit:
                # Convert F to C: (F - 32) * 5/9
                c_val = (float(val) - 32) * 5.0 / 9.0
                trans["value"] = round(c_val, 1)
                trans["unit"] = "C"
                logger.info(f"Converted temperature from {val} F to {trans['value']} C")
                
        # Metric Conversions: e.g. lbs to kg for Weight
        if m_type == "Weight" and val is not None and unit:
            clean_unit = str(unit).strip().lower()
            if "lb" in clean_unit or "pound" in clean_unit:
                # Convert lbs to kg: lbs * 0.45359237
                kg_val = float(val) * 0.45359237
                trans["value"] = round(kg_val, 1)
                trans["unit"] = "kg"
                logger.info(f"Converted weight from {val} lbs to {trans['value']} kg")
                
        # Metric Conversions: e.g. inches to cm for Height
        if m_type == "Height" and val is not None and unit:
            clean_unit = str(unit).strip().lower()
            if "in" in clean_unit or "inch" in clean_unit:
                # Convert inches to cm: inches * 2.54
                cm_val = float(val) * 2.54
                trans["value"] = round(cm_val, 1)
                trans["unit"] = "cm"
                logger.info(f"Converted height from {val} in to {trans['value']} cm")
                
        return trans

    def transform_health_record(self, cleaned_row):
        """Maps health record codes to IDs."""
        trans = cleaned_row.copy()
        
        pat_code = str(trans.get("patient_code")).strip()
        pat = self.session.query(Patient).filter_by(patient_code=pat_code).first()
        trans["patient_id"] = pat.id if pat else None
        
        doc_lic = str(trans.get("doctor_license")).strip()
        doc = self.session.query(Doctor).filter_by(license_reference=doc_lic).first()
        trans["doctor_id"] = doc.id if doc else None
        
        if trans.get("visit_date") and isinstance(trans["visit_date"], str):
            trans["visit_date"] = parse_date(trans["visit_date"])
            
        return trans

    def transform_prescription(self, cleaned_row):
        """Maps prescription codes to internal DB identifiers."""
        trans = cleaned_row.copy()
        
        pat_code = str(trans.get("patient_code")).strip()
        pat = self.session.query(Patient).filter_by(patient_code=pat_code).first()
        trans["patient_id"] = pat.id if pat else None
        
        doc_lic = str(trans.get("doctor_license")).strip()
        doc = self.session.query(Doctor).filter_by(license_reference=doc_lic).first()
        trans["doctor_id"] = doc.id if doc else None
        
        med_code = str(trans.get("medicine_code")).strip().upper()
        med = self.session.query(Medicine).filter_by(medicine_code=med_code).first()
        trans["medicine_id"] = med.id if med else None
        
        if trans.get("date_prescribed") and isinstance(trans["date_prescribed"], str):
            trans["date_prescribed"] = parse_date(trans["date_prescribed"])
            
        return trans

    def transform_lab_result(self, cleaned_row):
        """Maps cleaned lab result to DB parameters (resolves Order ID reference)."""
        trans = cleaned_row.copy()
        # Direct copy as order_id is parsed in cleaning step
        return trans

    def transform_allergy(self, cleaned_row):
        """Maps patient codes to internal IDs for allergies."""
        trans = cleaned_row.copy()
        pat_code = str(trans.get("patient_code")).strip()
        pat = self.session.query(Patient).filter_by(patient_code=pat_code).first()
        trans["patient_id"] = pat.id if pat else None
        return trans

    def transform_doctor_shift(self, cleaned_row):
        """Maps doctor licenses to internal IDs for scheduling shifts."""
        trans = cleaned_row.copy()
        doc_lic = str(trans.get("doctor_license")).strip()
        doc = self.session.query(Doctor).filter_by(license_reference=doc_lic).first()
        trans["doctor_id"] = doc.id if doc else None
        return trans
