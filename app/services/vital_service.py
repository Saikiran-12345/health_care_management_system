from datetime import datetime
from app.services.base import BaseService
from app.models.vital import VitalRecord
from app.models.patient import Patient
from app.models.audit import AuditLog
from app.utils.helpers import parse_datetime
import pandas as pd
import numpy as np

class VitalService(BaseService):
    """VitalService managing patient vital records and computing pandas-based trend lines.
    
    SAFETY COMPLIANCE NOTE:
    Calculated stats are statistical summaries of stored records only. The system does
    not offer medical interpretations, diagnostic suggestions, or threshold notifications.
    """
    
    def create_vital_record(self, patient_id, measurement_type, value, unit, recorded_date, 
                            recorded_by_id, notes=None, ip_address=None, user_agent=None):
        """Logs a vital measurement, auto-checking physiological bounds."""
        patient = self.session.get(Patient, patient_id)
        if not patient or patient.status != "Active":
            return None, "Active Patient profile not found."
            
        date_parsed = parse_datetime(recorded_date) or datetime.utcnow()
        
        try:
            val_float = float(value)
        except (ValueError, TypeError):
            return None, "Value must be a valid numeric measurement."
            
        try:
            vital = VitalRecord(
                patient_id=patient_id,
                measurement_type=measurement_type.strip(),
                value=val_float,
                unit=unit.strip(),
                recorded_date=date_parsed,
                recorded_by_id=recorded_by_id,
                notes=notes
            )
            self.add(vital)
            self.commit()
            
            # Audit log
            log = AuditLog(
                user_id=recorded_by_id,
                action="CREATE",
                module="Vitals",
                record_id=vital.id,
                description=f"Logged vital {vital.measurement_type}: {vital.value} {vital.unit} ({vital.status}) for patient ID {patient_id}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return vital, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating vital record: {str(e)}")
            return None, "An error occurred while logging the vital record."

    def get_vital_trends(self, patient_id, measurement_type, limit=10):
        """Computes statistical summaries for vital entries using Pandas and NumPy."""
        records = self.session.query(VitalRecord).filter_by(
            patient_id=patient_id,
            measurement_type=measurement_type
        ).order_by(VitalRecord.recorded_date.asc()).all()
        
        if not records or len(records) < 2:
            return {
                "count": len(records),
                "data_points": [{"date": r.recorded_date.isoformat(), "value": r.value} for r in records],
                "latest_value": records[-1].value if records else None,
                "latest_status": records[-1].status if records else None,
                "mean": records[-1].value if records else None,
                "std_dev": 0.0,
                "percent_change": 0.0,
                "rolling_avg": records[-1].value if records else None,
                "trend_direction": "Stable"
            }
            
        # Parse data into lists
        dates = [r.recorded_date for r in records]
        values = [r.value for r in records]
        
        # Load into Pandas DataFrame for calculations
        df = pd.DataFrame({
            "date": dates,
            "value": values
        })
        
        # Calculate statistics
        mean_val = float(df["value"].mean())
        std_val = float(df["value"].std()) if len(df["value"]) > 1 else 0.0
        
        # Calculate percent change between the last two points
        latest_val = float(df["value"].iloc[-1])
        prev_val = float(df["value"].iloc[-2])
        percent_change = 0.0
        if prev_val != 0:
            percent_change = float(((latest_val - prev_val) / prev_val) * 100)
            
        # Calculate a 3-period rolling average
        df["rolling"] = df["value"].rolling(window=3, min_periods=1).mean()
        latest_rolling = float(df["rolling"].iloc[-1])
        
        # Determine trend direction using basic slope calculation or diff
        diff = latest_val - prev_val
        if diff > 0.05 * prev_val:
            trend = "Increasing"
        elif diff < -0.05 * prev_val:
            trend = "Decreasing"
        else:
            trend = "Stable"
            
        return {
            "count": len(records),
            "data_points": [{"date": r.recorded_date.isoformat(), "value": r.value} for r in records[-limit:]],
            "latest_value": latest_val,
            "latest_status": records[-1].status,
            "mean": round(mean_val, 2),
            "std_dev": round(std_val, 2),
            "percent_change": round(percent_change, 2),
            "rolling_avg": round(latest_rolling, 2),
            "trend_direction": trend
        }

    def get_patient_vitals_summary(self, patient_id):
        """Fetches the latest reading for each vital measurement type of a patient."""
        types = ["Height", "Weight", "Temperature", "SystolicBP", "DiastolicBP", "HeartRate", "BloodGlucose"]
        summary = {}
        
        for t in types:
            latest = self.session.query(VitalRecord).filter_by(
                patient_id=patient_id,
                measurement_type=t
            ).order_by(VitalRecord.recorded_date.desc()).first()
            if latest:
                summary[t] = {
                    "value": latest.value,
                    "unit": latest.unit,
                    "date": latest.recorded_date,
                    "status": latest.status,
                    "notes": latest.notes
                }
        return summary
