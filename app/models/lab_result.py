from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
from datetime import datetime

class LabResult(BaseModel):
    """LabResult Model storing structured parameters for completed lab orders."""
    __tablename__ = "lab_results"
    
    lab_order_id = db.Column(db.Integer, db.ForeignKey("lab_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    
    parameter_name = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(30), nullable=False)
    reference_range = db.Column(db.String(50), nullable=True) # e.g., 4.0 - 11.0
    
    is_abnormal = db.Column(db.Boolean, nullable=False, default=False, index=True)
    remarks = db.Column(db.Text, nullable=True)
    analyzed_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Relationships
    lab_order = relationship("LabOrder", back_populates="results")

    def __init__(self, lab_order_id, parameter_name, value, unit, reference_range=None, is_abnormal=False, remarks=None, analyzed_date=None):
        self.lab_order_id = lab_order_id
        self.parameter_name = parameter_name.strip()
        self.value = value
        self.unit = unit.strip()
        self.reference_range = reference_range
        self.is_abnormal = is_abnormal
        self.remarks = remarks
        self.analyzed_date = analyzed_date or datetime.utcnow()

    def __repr__(self):
        return f"<LabResult Order:{self.lab_order_id} Param:{self.parameter_name} Val:{self.value} Abn:{self.is_abnormal}>"
