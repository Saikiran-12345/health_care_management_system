from app.services.base import BaseService
from app.models.patient import Patient
from app.models.immunization import Immunization
from app.models.vital import VitalRecord
from app.models.audit import AuditLog
from datetime import datetime
import pandas as pd

class PediatricsService(BaseService):
    """PediatricsService managing pediatric growth registries and immunization milestones."""

    def get_pediatric_patients(self):
        """Fetches all active patients under 18 years of age."""
        patients = self.session.query(Patient).all()
        ped_list = []
        for pat in patients:
            if pat.age < 18:
                ped_list.append(pat)
        return ped_list

    def calculate_growth_percentile(self, patient_id):
        """Computes growth tracking percentiles relative to standard weight parameters."""
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."

        latest_weight = self.session.query(VitalRecord).filter_by(
            patient_id=patient_id, measurement_type="Weight"
        ).order_by(VitalRecord.id.desc()).first()

        weight_val = latest_weight.value if latest_weight else 20.0
        age = pat.age

        # Standard assessment milestones
        percentile = 50.0
        if age > 0:
            # Simple mock percentile calculation
            ratio = weight_val / (age * 3.5 + 4.0)
            percentile = ratio * 50.0
            if percentile > 99.0:
                percentile = 99.0
            elif percentile < 1.0:
                percentile = 1.0

        if percentile < 10.0:
            category = "Underweight / Nutritional Review Needed"
        elif percentile < 85.0:
            category = "Healthy Standard Percentile Growth"
        else:
            category = "Overweight / Pediatric Dietary Consultation"

        return {
            "percentile": round(percentile, 1),
            "category": category,
            "weight": weight_val,
            "age": age,
            "checked_at": datetime.utcnow()
        }, None

    def calculate_pediatric_registry_stats(self):
        """Runs statistical aggregations for pediatric vital parameters using Pandas."""
        patients = self.get_pediatric_patients()
        if not patients:
            return {
                "total_monitored": 0,
                "avg_pediatric_weight": 0.0
            }

        data = []
        for p in patients:
            latest_w = self.session.query(VitalRecord).filter_by(
                patient_id=p.id, measurement_type="Weight"
            ).order_by(VitalRecord.id.desc()).first()
            if latest_w:
                data.append({"weight": latest_w.value})

        if not data:
            return {
                "total_monitored": len(patients),
                "avg_pediatric_weight": 0.0
            }

        df = pd.DataFrame(data)
        avg_w = df["weight"].mean()

        return {
            "total_monitored": len(patients),
            "avg_pediatric_weight": round(float(avg_w), 1)
        }
