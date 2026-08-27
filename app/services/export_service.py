import pandas as pd
import json
from io import StringIO
from app.services.base import BaseService
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.vital import VitalRecord
from app.models.health_record import HealthRecord
from app.models.prescription import Prescription
from app.models.audit import AuditLog

class ExportService(BaseService):
    """ExportService serializing DB models to CSV or JSON strings using Pandas."""
    
    def export_patients(self, format_type="csv"):
        """Exports all patient records."""
        records = self.session.query(Patient).all()
        data = [r.to_dict(exclude=["user_id"]) for r in records]
        return self._serialize(data, format_type, "patients")

    def export_appointments(self, format_type="csv"):
        """Exports appointment data."""
        records = self.session.query(Appointment).all()
        data = []
        for r in records:
            d = r.to_dict()
            d["patient_name"] = r.patient.full_name
            d["patient_code"] = r.patient.patient_code
            d["doctor_name"] = r.doctor.name
            d["doctor_license"] = r.doctor.license_reference
            d["department_name"] = r.department.name
            data.append(d)
        return self._serialize(data, format_type, "appointments")

    def export_vitals(self, format_type="csv"):
        """Exports vitals data logs."""
        records = self.session.query(VitalRecord).all()
        data = []
        for r in records:
            d = r.to_dict()
            d["patient_name"] = r.patient.full_name
            d["patient_code"] = r.patient.patient_code
            data.append(d)
        return self._serialize(data, format_type, "vitals")

    def export_health_records(self, format_type="csv"):
        """Exports clinical consult records."""
        records = self.session.query(HealthRecord).all()
        data = []
        for r in records:
            d = r.to_dict()
            d["patient_name"] = r.patient.full_name
            d["patient_code"] = r.patient.patient_code
            d["doctor_name"] = r.doctor.name
            d["doctor_license"] = r.doctor.license_reference
            data.append(d)
        return self._serialize(data, format_type, "health_records")

    def export_prescriptions(self, format_type="csv"):
        """Exports prescription items."""
        records = self.session.query(Prescription).all()
        data = []
        for r in records:
            for item in r.items:
                data.append({
                    "prescription_id": r.id,
                    "patient_name": r.patient.full_name,
                    "patient_code": r.patient.patient_code,
                    "doctor_name": r.doctor.name,
                    "doctor_license": r.doctor.license_reference,
                    "date_prescribed": r.date_prescribed.isoformat(),
                    "medicine_code": item.medicine.medicine_code,
                    "medicine_name": item.medicine.name,
                    "dosage": item.dosage,
                    "frequency": item.frequency,
                    "duration": item.duration,
                    "instructions": item.instructions
                })
        return self._serialize(data, format_type, "prescriptions")

    def _serialize(self, data, format_type, module_name):
        """Internal helper to convert dictionary lists to CSV or JSON streams."""
        if not data:
            return "" if format_type == "csv" else "[]"
            
        try:
            # Audit log the export action
            from flask import session
            user_id = session.get("user_id") if session else None
            log = AuditLog(
                user_id=user_id,
                action="EXPORT",
                module=module_name.title(),
                description=f"Exported {len(data)} records in {format_type.upper()} format."
            )
            self.add(log)
            self.commit()
            
            if format_type.lower() == "json":
                return json.dumps(data, default=str, indent=2)
            else:
                # Convert list of dicts to CSV using pandas
                df = pd.DataFrame(data)
                # Output to string buffer
                output = StringIO()
                df.to_csv(output, index=False)
                return output.getvalue()
        except Exception as e:
            self.logger.error(f"Error serializing export data for {module_name}: {e}")
            raise e
