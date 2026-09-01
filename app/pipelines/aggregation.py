import pandas as pd
import numpy as np
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.department import Department
from app.models.vital import VitalRecord
from app.models.prescription import Prescription, PrescriptionItem
import logging

logger = logging.getLogger(__name__)

class Aggregator:
    """Aggregator class utilizing Pandas and NumPy to compute clinical and operational metrics."""
    
    def __init__(self, db_session):
        self.session = db_session

    def aggregate_appointments_by_month(self):
        """Computes appointment counts grouped by month and status."""
        query = self.session.query(Appointment.appointment_date, Appointment.status).all()
        if not query:
            return {}
            
        df = pd.DataFrame(query, columns=["date", "status"])
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M").astype(str)
        
        # Pivot table grouping
        pivot = df.pivot_table(index="month", columns="status", aggfunc="size", fill_value=0)
        return pivot.to_dict(orient="index")

    def aggregate_patients_by_department(self):
        """Calculates patient distribution across clinical departments."""
        query = self.session.query(
            Department.name,
            Appointment.patient_id
        ).join(Appointment, Department.id == Appointment.department_id).all()
        
        if not query:
            return {}
            
        df = pd.DataFrame(query, columns=["department", "patient_id"])
        # Group by department and count UNIQUE patient IDs
        grouped = df.groupby("department")["patient_id"].nunique()
        return grouped.to_dict()

    def aggregate_vital_statistics(self):
        """Computes statistical metrics (mean, median, std) for each vital measurement type."""
        query = self.session.query(
            VitalRecord.measurement_type,
            VitalRecord.value,
            VitalRecord.unit
        ).all()
        
        if not query:
            return {}
            
        df = pd.DataFrame(query, columns=["type", "value", "unit"])
        stats = {}
        
        for name, group in df.groupby("type"):
            unit = group["unit"].iloc[0]
            vals = group["value"].to_numpy() # Convert to NumPy array
            
            stats[name] = {
                "unit": unit,
                "count": int(len(vals)),
                "mean": float(np.mean(vals)),
                "median": float(np.median(vals)),
                "std_dev": float(np.std(vals)) if len(vals) > 1 else 0.0,
                "min": float(np.min(vals)),
                "max": float(np.max(vals))
            }
        return stats

    def aggregate_prescriptions_count(self):
        """Aggregates prescription count summaries grouped by status."""
        query = self.session.query(Prescription.status).all()
        if not query:
            return {}
            
        df = pd.DataFrame(query, columns=["status"])
        counts = df.groupby("status").size()
        return counts.to_dict()

    def aggregate_appointment_completion_rates(self):
        """Calculates completed appointments percentage rate."""
        query = self.session.query(Appointment.status).all()
        if not query:
            return {"Completed": 0.0, "Cancelled": 0.0, "No-show": 0.0, "Scheduled/Confirmed": 0.0}
            
        df = pd.DataFrame(query, columns=["status"])
        total = len(df)
        
        completed = len(df[df["status"] == "Completed"])
        cancelled = len(df[df["status"] == "Cancelled"])
        noshow = len(df[df["status"] == "No-show"])
        active = len(df[df["status"].isin(["Scheduled", "Confirmed"])])
        
        return {
            "completion_rate": round((completed / total) * 100, 2),
            "cancellation_rate": round((cancelled / total) * 100, 2),
            "noshow_rate": round((noshow / total) * 100, 2),
            "active_rate": round((active / total) * 100, 2),
            "total_appointments": total
        }

    def run_all_aggregations(self):
        """Executes all aggregation pipelines and returns a complete system summary."""
        try:
            return {
                "appointments_by_month": self.aggregate_appointments_by_month(),
                "patients_by_department": self.aggregate_patients_by_department(),
                "vital_statistics": self.aggregate_vital_statistics(),
                "prescriptions": self.aggregate_prescriptions_count(),
                "appointment_metrics": self.aggregate_appointment_completion_rates(),
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to run pipeline aggregations: {e}")
            return {"error": str(e)}
