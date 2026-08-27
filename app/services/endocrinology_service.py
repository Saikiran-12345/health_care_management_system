from app.services.base import BaseService
from app.models.patient import Patient
from app.models.vital import VitalRecord
from app.models.audit import AuditLog
from datetime import datetime
import pandas as pd

class EndocrinologyService(BaseService):
    """EndocrinologyService managing diabetes registries and metabolic tracking metrics."""

    def get_diabetic_patients(self):
        """Fetches all patients registered under diabetic surveillance."""
        patients = self.session.query(Patient).all()
        diabetic_list = []
        for pat in patients:
            # Check glucose records in vitals
            glucose_records = self.session.query(VitalRecord).filter(
                VitalRecord.patient_id == pat.id,
                VitalRecord.measurement_type == "BloodGlucose"
            ).count()
            if glucose_records > 0:
                diabetic_list.append(pat)
        return diabetic_list

    def evaluate_glycemic_control(self, patient_id):
        """Assesses latest blood glucose vitals and yields clinical alerts."""
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."

        latest_glucose = self.session.query(VitalRecord).filter_by(
            patient_id=patient_id, measurement_type="BloodGlucose"
        ).order_by(VitalRecord.id.desc()).first()

        if not latest_glucose:
            return {
                "glucose_value": None,
                "status": "No glucose records loaded.",
                "action_alert": "Glucose testing required."
            }, None

        val = latest_glucose.value
        
        # Ranges: Normal < 100 fasting, prediabetic 100-125, diabetic >= 126
        if val < 100.0:
            status = "Optimal Glycemic Control"
            alert = "Maintain regular diet and monitoring schedules."
        elif val < 126.0:
            status = "Pre-diabetic Range (Impaired Fasting Glucose)"
            alert = "Initiate dietary adjustments and recheck glycated levels."
        else:
            status = "Hyperglycemia / Diabetic Range"
            alert = "Physician intervention recommended. Audit metabolic stats."

        return {
            "glucose_value": val,
            "status": status,
            "action_alert": alert,
            "recorded_date": latest_glucose.recorded_date
        }, None

    def calculate_endocrinology_stats(self):
        """Runs statistical aggregations for metabolic vitals via Pandas."""
        records = self.session.query(VitalRecord).filter_by(
            measurement_type="BloodGlucose"
        ).all()

        if not records:
            return {
                "overall_glucose_avg": 0.0,
                "max_recorded_glucose": 0.0,
                "surveillance_count": 0
            }

        data = [{"value": r.value} for r in records]
        df = pd.DataFrame(data)
        
        avg_val = df["value"].mean()
        max_val = df["value"].max()

        return {
            "overall_glucose_avg": round(float(avg_val), 1),
            "max_recorded_glucose": round(float(max_val), 1),
            "surveillance_count": len(df)
        }
