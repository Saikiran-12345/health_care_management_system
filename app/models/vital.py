from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship

class VitalRecord(BaseModel):
    """VitalRecord Model representing recorded physiological measurements.
    
    SAFETY COMPLIANCE NOTE:
    This model provides range classification (Normal / OutOfRange) based on standard reference
    thresholds for display purposes. It must NOT be used as a clinical diagnostic tool or
    to replace professional medical assessments.
    """
    __tablename__ = "vital_records"
    
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    measurement_type = db.Column(db.String(50), nullable=False, index=True)  # Height, Weight, Temp, SystolicBP, DiastolicBP, HeartRate, BloodGlucose
    value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    recorded_date = db.Column(db.DateTime, nullable=False, index=True)
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    
    status = db.Column(db.String(20), nullable=False, default="Normal")  # Normal, OutOfRange
    notes = db.Column(db.Text, nullable=True)
    
    # Relationships
    patient = relationship("Patient", back_populates="vitals")
    recorded_by = relationship("User")

    def __init__(self, patient_id, measurement_type, value, unit, recorded_date, recorded_by_id, notes=None):
        self.patient_id = patient_id
        self.measurement_type = measurement_type.strip()
        self.value = float(value)
        self.unit = unit.strip()
        self.recorded_date = recorded_date
        self.recorded_by_id = recorded_by_id
        self.notes = notes
        self.status = self.classify_vital()

    def classify_vital(self):
        """Simple baseline range categorizer. This is NOT a medical diagnosis."""
        t = self.measurement_type.lower()
        val = self.value
        
        # Ranges:
        # Height: 50cm to 250cm
        # Weight: 2kg to 300kg
        # Temp: 35.0C to 42.0C (Normal: 36.1C to 37.8C)
        # SystolicBP: Normal: 90 to 120 mmHg
        # DiastolicBP: Normal: 60 to 80 mmHg
        # HeartRate: Normal: 60 to 100 bpm
        # BloodGlucose: Normal: 70 to 140 mg/dL (fasting/random broad ranges)
        
        if "temp" in t:
            if 36.0 <= val <= 37.8:
                return "Normal"
        elif "systolic" in t:
            if 90 <= val <= 120:
                return "Normal"
        elif "diastolic" in t:
            if 60 <= val <= 80:
                return "Normal"
        elif "heart" in t or "pulse" in t:
            if 60 <= val <= 100:
                return "Normal"
        elif "glucose" in t:
            if 70 <= val <= 140:
                return "Normal"
        elif "height" in t:
            if 100 <= val <= 220:
                return "Normal"
        elif "weight" in t:
            if 30 <= val <= 150:
                return "Normal"
        else:
            return "Normal"  # For unspecified vital categories, default to Normal
            
        return "OutOfRange"

    def __repr__(self):
        return f"<VitalRecord {self.id} Patient:{self.patient_id} {self.measurement_type}:{self.value}{self.unit}>"
