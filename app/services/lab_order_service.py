from app.services.base import BaseService
from app.models.lab_order import LabOrder
from app.models.lab_result import LabResult
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.audit import AuditLog
from datetime import datetime

class LabOrderService(BaseService):
    """LabOrderService managing diagnostic test requests and laboratory results."""

    def get_patient_lab_orders(self, patient_id):
        """Returns all laboratory orders for a patient chart."""
        return self.session.query(LabOrder).filter_by(patient_id=patient_id).order_by(LabOrder.id.desc()).all()

    def get_lab_order_by_id(self, order_id):
        """Returns a laboratory order by primary key."""
        return self.session.query(LabOrder).filter_by(id=order_id).first()

    def create_lab_order(self, patient_id, doctor_id, test_name, code, priority="Routine", instructions=None, user_id=None):
        """Creates a diagnostic lab order request."""
        test_name = test_name.strip()
        code = code.upper().strip()
        
        # Validation checks
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."
            
        doc = self.session.query(Doctor).filter_by(id=doctor_id).first()
        if not doc:
            return None, "Attending doctor profile not found."
            
        if not test_name or not code:
            return None, "Test name and unique code prefix are required."
            
        if priority not in ["Routine", "Urgent", "STAT"]:
            return None, "Invalid test priority classification."

        order = LabOrder(
            patient_id=patient_id,
            doctor_id=doctor_id,
            test_name=test_name,
            code=code,
            priority=priority,
            status="Ordered",
            instructions=instructions
        )
        self.add(order)
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="LabOrders",
            record_id=order.id,
            description=f"Created lab order {code} ({test_name}) for patient {pat.patient_code} - Priority: {priority}"
        )
        self.add(log)
        self.commit()

        return order, None

    def add_lab_result(self, order_id, parameter_name, value, unit, remarks=None, user_id=None):
        """Adds a laboratory test result parameter and auto-validates reference ranges."""
        order = self.get_lab_order_by_id(order_id)
        if not order:
            return None, "Laboratory order not found."
            
        if order.status == "Completed":
            pass # Allow adding multiple parameters to a completed report
            
        if not parameter_name or value is None or not unit:
            return None, "Parameter name, value, and units are required."

        # Define typical diagnostic reference ranges for automatic abnormality flagging
        ref_ranges = {
            "hba1c": ("4.0 - 5.6", 4.0, 5.6),
            "hemoglobin": ("12.0 - 17.5", 12.0, 17.5),
            "cholesterol": ("< 200.0", 0.0, 200.0),
            "glucose": ("70.0 - 99.0", 70.0, 99.0),
            "potassium": ("3.5 - 5.1", 3.5, 5.1),
            "sodium": ("135.0 - 145.0", 135.0, 145.0),
            "wbc": ("4.0 - 11.0", 4.0, 11.0),
            "creatinine": ("0.6 - 1.2", 0.6, 1.2)
        }

        # Check key mapping
        key = parameter_name.lower().strip()
        ref_str = "Not Checked"
        is_abnormal = False
        
        for k, (range_str, low, high) in ref_ranges.items():
            if k in key:
                ref_str = range_str
                # Check bounds
                if value < low or value > high:
                    is_abnormal = True
                break

        result = LabResult(
            lab_order_id=order_id,
            parameter_name=parameter_name,
            value=value,
            unit=unit,
            reference_range=ref_str,
            is_abnormal=is_abnormal,
            remarks=remarks
        )
        self.add(result)
        
        # Update order status
        order.status = "Completed"
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="UPDATE",
            module="LabOrders",
            record_id=order.id,
            description=f"Added result parameter '{parameter_name}' = {value} {unit}. Abnormal: {is_abnormal}"
        )
        self.add(log)
        self.commit()

        return result, None

    def search_lab_orders_paginated(self, query=None, status=None, priority=None, page=1, per_page=15):
        """Lists and searches through diagnostic lab order logs."""
        q = self.session.query(LabOrder)
        if status:
            q = q.filter(LabOrder.status == status)
        if priority:
            q = q.filter(LabOrder.priority == priority)
        if query:
            query_clean = f"%{query.strip()}%"
            # Join with patient to search by name/code
            q = q.join(Patient).filter(
                (Patient.first_name.like(query_clean)) |
                (Patient.last_name.like(query_clean)) |
                (Patient.patient_code.like(query_clean)) |
                (LabOrder.code.like(query_clean)) |
                (LabOrder.test_name.like(query_clean))
            )
            
        q = q.order_by(LabOrder.id.desc())
        return q.paginate(page=page, per_page=per_page, error_out=False)
