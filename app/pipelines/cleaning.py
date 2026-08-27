import pandas as pd
from app.utils.helpers import normalize_text, parse_date, parse_datetime
import logging

logger = logging.getLogger(__name__)

class Cleaner:
    """Cleaner class implementing sanitization operations for raw pipeline records."""
    
    @staticmethod
    def remove_duplicates(records, unique_keys):
        """Uses Pandas to find and drop duplicate dict records based on key columns."""
        if not records:
            return []
            
        try:
            df = pd.DataFrame(records)
            # Find duplicate rows
            initial_count = len(df)
            # Drop duplicates by matching keys
            df.drop_duplicates(subset=unique_keys, keep="first", inplace=True)
            cleaned_records = df.to_dict(orient="records")
            removed_count = initial_count - len(cleaned_records)
            if removed_count > 0:
                logger.info(f"Deduplicated {removed_count} records from dataset.")
            return cleaned_records
        except Exception as e:
            logger.error(f"Error deduplicating dataset: {e}")
            # Fallback manual deduplication
            seen = set()
            deduped = []
            for r in records:
                key = tuple(str(r.get(k, "")).strip().lower() for k in unique_keys)
                if key not in seen:
                    seen.add(key)
                    deduped.append(r)
            return deduped

    def clean_patient(self, row):
        """Sanitizes raw patient rows, normalizes casing, and standardizes spacing."""
        cleaned = row.copy()
        
        # Trim names and capitalize
        if cleaned.get("first_name"):
            cleaned["first_name"] = str(cleaned["first_name"]).strip().title()
        if cleaned.get("last_name"):
            cleaned["last_name"] = str(cleaned["last_name"]).strip().title()
            
        # Lowercase email
        if cleaned.get("email"):
            cleaned["email"] = str(cleaned["email"]).strip().lower()
            
        # Clean phone
        if cleaned.get("phone"):
            cleaned["phone"] = re_clean_phone(str(cleaned["phone"]))
            
        # Normalize text inputs
        for txt_field in ["address", "emergency_name", "emergency_rel"]:
            if cleaned.get(txt_field):
                cleaned[txt_field] = normalize_text(cleaned[txt_field])
                
        # Parse date representation
        if cleaned.get("dob"):
            parsed = parse_date(str(cleaned["dob"]))
            if parsed:
                cleaned["dob"] = parsed.isoformat()
                
        return cleaned

    def clean_appointment(self, row):
        """Standardizes appointment time slots, reasons, and notes."""
        cleaned = row.copy()
        
        if cleaned.get("patient_code"):
            cleaned["patient_code"] = str(cleaned["patient_code"]).strip().upper()
            
        if cleaned.get("doctor_license"):
            cleaned["doctor_license"] = str(cleaned["doctor_license"]).strip().upper()
            
        if cleaned.get("appointment_date"):
            parsed = parse_date(str(cleaned["appointment_date"]))
            if parsed:
                cleaned["appointment_date"] = parsed.isoformat()
                
        if cleaned.get("time_slot"):
            cleaned["time_slot"] = str(cleaned["time_slot"]).strip().replace(" ", "")
            
        if cleaned.get("reason"):
            cleaned["reason"] = normalize_text(cleaned["reason"])
            
        if cleaned.get("notes"):
            cleaned["notes"] = normalize_text(cleaned["notes"])
            
        return cleaned

    def clean_vital(self, row):
        """Sanitizes vital signs measurements and unit strings."""
        cleaned = row.copy()
        
        if cleaned.get("patient_code"):
            cleaned["patient_code"] = str(cleaned["patient_code"]).strip().upper()
            
        if cleaned.get("measurement_type"):
            # Standardize casings (e.g. Heartrate -> HeartRate)
            t = str(cleaned["measurement_type"]).strip().lower()
            if "height" in t:
                cleaned["measurement_type"] = "Height"
            elif "weight" in t:
                cleaned["measurement_type"] = "Weight"
            elif "temp" in t:
                cleaned["measurement_type"] = "Temperature"
            elif "systolic" in t:
                cleaned["measurement_type"] = "SystolicBP"
            elif "diastolic" in t:
                cleaned["measurement_type"] = "DiastolicBP"
            elif "heart" in t or "pulse" in t:
                cleaned["measurement_type"] = "HeartRate"
            elif "glucose" in t or "sugar" in t:
                cleaned["measurement_type"] = "BloodGlucose"
                
        if cleaned.get("value") is not None:
            try:
                cleaned["value"] = float(str(cleaned["value"]).strip())
            except ValueError:
                pass
                
        if cleaned.get("unit"):
            cleaned["unit"] = str(cleaned["unit"]).strip()
            
        if cleaned.get("recorded_date"):
            parsed = parse_datetime(str(cleaned["recorded_date"]))
            if parsed:
                cleaned["recorded_date"] = parsed.isoformat()
                
        return cleaned

    def clean_health_record(self, row):
        """Trims consult clinical descriptions."""
        cleaned = row.copy()
        
        if cleaned.get("patient_code"):
            cleaned["patient_code"] = str(cleaned["patient_code"]).strip().upper()
            
        if cleaned.get("doctor_license"):
            cleaned["doctor_license"] = str(cleaned["doctor_license"]).strip().upper()
            
        if cleaned.get("visit_date"):
            parsed = parse_date(str(cleaned["visit_date"]))
            if parsed:
                cleaned["visit_date"] = parsed.isoformat()
                
        for field in ["symptoms", "observations", "treatment_notes"]:
            if cleaned.get(field):
                cleaned[field] = normalize_text(cleaned[field])
                
        return cleaned

    def clean_prescription(self, row):
        """Sanitizes pharmacy record values."""
        cleaned = row.copy()
        
        if cleaned.get("patient_code"):
            cleaned["patient_code"] = str(cleaned["patient_code"]).strip().upper()
            
        if cleaned.get("doctor_license"):
            cleaned["doctor_license"] = str(cleaned["doctor_license"]).strip().upper()
            
        if cleaned.get("medicine_code"):
            cleaned["medicine_code"] = str(cleaned["medicine_code"]).strip().upper()
            
        if cleaned.get("date_prescribed"):
            parsed = parse_date(str(cleaned["date_prescribed"]))
            if parsed:
                cleaned["date_prescribed"] = parsed.isoformat()
                
        if cleaned.get("dosage"):
            cleaned["dosage"] = str(cleaned["dosage"]).strip()
            
        if cleaned.get("frequency"):
            cleaned["frequency"] = str(cleaned["frequency"]).strip()
            
        if cleaned.get("duration") is not None:
            try:
                cleaned["duration"] = int(str(cleaned["duration"]).strip())
            except ValueError:
                pass
                
        return cleaned

    def clean_lab_result(self, row):
        """Sanitizes lab result columns, values, and units."""
        cleaned = row.copy()
        if cleaned.get("lab_order_id") is not None:
            try:
                cleaned["lab_order_id"] = int(str(cleaned["lab_order_id"]).strip())
            except ValueError:
                pass
        if cleaned.get("parameter_name"):
            cleaned["parameter_name"] = str(cleaned["parameter_name"]).strip()
        if cleaned.get("value") is not None:
            try:
                cleaned["value"] = float(str(cleaned["value"]).strip())
            except ValueError:
                pass
        if cleaned.get("unit"):
            cleaned["unit"] = str(cleaned["unit"]).strip()
        if cleaned.get("remarks"):
            cleaned["remarks"] = normalize_text(cleaned["remarks"])
        return cleaned

    def clean_allergy(self, row):
        """Sanitizes patient allergy rows and normalizes substances and types."""
        cleaned = row.copy()
        if cleaned.get("patient_code"):
            cleaned["patient_code"] = str(cleaned["patient_code"]).strip().upper()
        if cleaned.get("allergy_type"):
            cleaned["allergy_type"] = str(cleaned["allergy_type"]).strip().title()
        if cleaned.get("substance"):
            cleaned["substance"] = str(cleaned["substance"]).strip().title()
        if cleaned.get("severity"):
            cleaned["severity"] = str(cleaned["severity"]).strip().title()
        if cleaned.get("reaction_details"):
            cleaned["reaction_details"] = normalize_text(cleaned["reaction_details"])
        return cleaned

    def clean_doctor_shift(self, row):
        """Sanitizes doctor availability shifts columns."""
        cleaned = row.copy()
        if cleaned.get("doctor_license"):
            cleaned["doctor_license"] = str(cleaned["doctor_license"]).strip().upper()
        if cleaned.get("weekday"):
            cleaned["weekday"] = str(cleaned["weekday"]).strip().title()
        if cleaned.get("start_time"):
            cleaned["start_time"] = str(cleaned["start_time"]).strip().replace(" ", "")
        if cleaned.get("end_time"):
            cleaned["end_time"] = str(cleaned["end_time"]).strip().replace(" ", "")
        return cleaned


def re_clean_phone(phone_str):
    """Helper to strip parentheses, spaces, and hyphens from numbers."""
    import re
    # Remove non-numeric chars except leading '+'
    lead_plus = "+" if phone_str.startswith("+") else ""
    nums = re.sub(r"[^0-9]", "", phone_str)
    if lead_plus and not nums.startswith("+"):
        return f"{lead_plus}{nums}"
    return nums
