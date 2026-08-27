from app.services.base import BaseService
from app.models.patient import Patient
from app.models.vital import VitalRecord
from app.models.audit import AuditLog
from datetime import datetime
import pandas as pd

class CardiologyService(BaseService):
    """CardiologyService managing cardiovascular health registries and assessments."""

    def get_cardiology_patients(self):
        """Fetches all active patients with cardiology-related vital signs or diagnoses."""
        patients = self.session.query(Patient).all()
        cardio_list = []
        for pat in patients:
            # Check if patient has blood pressure records in vitals
            bp_records = self.session.query(VitalRecord).filter(
                VitalRecord.patient_id == pat.id,
                VitalRecord.measurement_type.in_(["SystolicBP", "DiastolicBP"])
            ).count()
            if bp_records > 0:
                cardio_list.append(pat)
        return cardio_list

    def calculate_cardiovascular_risk(self, patient_id):
        """Computes a mock Framingham-based cardiovascular risk index percentage."""
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."

        # Fetch latest vitals for calculation
        latest_sys = self.session.query(VitalRecord).filter_by(
            patient_id=patient_id, measurement_type="SystolicBP"
        ).order_by(VitalRecord.id.desc()).first()
        
        latest_dia = self.session.query(VitalRecord).filter_by(
            patient_id=patient_id, measurement_type="DiastolicBP"
        ).order_by(VitalRecord.id.desc()).first()

        sys_val = latest_sys.value if latest_sys else 120.0
        dia_val = latest_dia.value if latest_dia else 80.0
        age = pat.age

        # Standard assessment calculations
        risk_score = 5.0
        if age > 40:
            risk_score += (age - 40) * 0.4
        
        if sys_val > 140.0 or dia_val > 90.0:
            risk_score += 8.5
        elif sys_val > 130.0 or dia_val > 85.0:
            risk_score += 4.0
            
        # Categorize
        if risk_score < 10.0:
            category = "Low Risk"
        elif risk_score < 20.0:
            category = "Borderline / Moderate Risk"
        else:
            category = "High Cardiovascular Risk"

        return {
            "risk_score_percent": round(risk_score, 1),
            "category": category,
            "assessed_at": datetime.utcnow(),
            "systolic": sys_val,
            "diastolic": dia_val,
            "age": age
        }, None

    def audit_cardiology_registry(self, user_id=None):
        """Computes aggregate metrics of the cardiology registry utilizing Pandas."""
        vitals = self.session.query(VitalRecord).filter(
            VitalRecord.measurement_type.in_(["SystolicBP", "DiastolicBP"])
        ).all()

        if not vitals:
            return {
                "avg_systolic": 120.0,
                "avg_diastolic": 80.0,
                "total_assessments": 0
            }

        data = []
        for v in vitals:
            data.append({
                "type": v.measurement_type,
                "value": v.value
            })

        df = pd.DataFrame(data)
        sys_avg = df[df["type"] == "SystolicBP"]["value"].mean()
        dia_avg = df[df["type"] == "DiastolicBP"]["value"].mean()

        # Audit logger entry
        log = AuditLog(
            user_id=user_id,
            action="IMPORT",
            module="CardiologyRegistry",
            record_id=0,
            description="Generated cardiology statistical aggregate audits report."
        )
        self.session.add(log)
        self.session.commit()

        return {
            "avg_systolic": round(float(sys_avg or 120.0), 1),
            "avg_diastolic": round(float(dia_avg or 80.0), 1),
            "total_assessments": len(df)
        }
