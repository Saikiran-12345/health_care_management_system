from datetime import datetime
from app.services.base import BaseService
from app.models.medicine import Medicine
from app.models.audit import AuditLog
from app.utils.helpers import normalize_text
from sqlalchemy import or_

class MedicineService(BaseService):
    """MedicineService managing CRUD operations for the medicine catalogue."""
    
    def create_medicine(self, medicine_code, name, generic_name, dosage_description, form,
                        status="Active", notes=None, ip_address=None, user_agent=None):
        """Adds a new Medicine record to the catalog, checking for code conflicts."""
        medicine_code = medicine_code.upper().strip()
        name = normalize_text(name)
        generic_name = normalize_text(generic_name)
        dosage_description = dosage_description.strip()
        form = form.strip()
        
        if not medicine_code or not name or not generic_name or not dosage_description or not form:
            return None, "All medicine details are required."
            
        # Check code conflict
        existing = self.session.query(Medicine).filter_by(medicine_code=medicine_code).first()
        if existing:
            return None, f"Medicine code '{medicine_code}' is already registered."
            
        try:
            medicine = Medicine(
                medicine_code=medicine_code,
                name=name,
                generic_name=generic_name,
                dosage_description=dosage_description,
                form=form,
                status=status,
                notes=notes
            )
            self.add(medicine)
            self.commit()
            
            # Audit log
            log = AuditLog(
                user_id=session_user_id(),
                action="CREATE",
                module="Medicines",
                record_id=medicine.id,
                description=f"Added medicine to registry: {medicine.name} (Code: {medicine.medicine_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return medicine, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating medicine: {str(e)}")
            return None, "An error occurred while adding the medicine."

    def update_medicine(self, medicine_id, name, generic_name, dosage_description, form,
                        status="Active", notes=None, ip_address=None, user_agent=None):
        """Updates medicine record entries."""
        medicine = self.session.get(Medicine, medicine_id)
        if not medicine:
            return None, "Medicine not found."
            
        name = normalize_text(name)
        generic_name = normalize_text(generic_name)
        dosage_description = dosage_description.strip()
        form = form.strip()
        
        if not name or not generic_name or not dosage_description or not form:
            return None, "All medicine details are required."
            
        try:
            old_name = medicine.name
            medicine.name = name
            medicine.generic_name = generic_name
            medicine.dosage_description = dosage_description
            medicine.form = form
            medicine.status = status
            medicine.notes = notes
            medicine.updated_at = datetime.utcnow()
            
            self.add(medicine)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE",
                module="Medicines",
                record_id=medicine.id,
                description=f"Updated medicine details for {old_name} (Code: {medicine.medicine_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return medicine, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating medicine: {str(e)}")
            return None, "An error occurred while updating the medicine details."

    def deactivate_medicine(self, medicine_id, ip_address=None, user_agent=None):
        """Soft deactivates a medicine catalog item."""
        medicine = self.session.get(Medicine, medicine_id)
        if not medicine:
            return False, "Medicine not found."
        try:
            medicine.status = "Inactive"
            medicine.updated_at = datetime.utcnow()
            self.add(medicine)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="DEACTIVATE",
                module="Medicines",
                record_id=medicine.id,
                description=f"Deactivated medicine in catalog: {medicine.name} ({medicine.medicine_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error deactivating medicine: {e}")
            return False, "An error occurred."

    def activate_medicine(self, medicine_id, ip_address=None, user_agent=None):
        """Re-activates a medicine catalog item."""
        medicine = self.session.get(Medicine, medicine_id)
        if not medicine:
            return False, "Medicine not found."
        try:
            medicine.status = "Active"
            medicine.updated_at = datetime.utcnow()
            self.add(medicine)
            
            log = AuditLog(
                user_id=session_user_id(),
                action="ACTIVATE",
                module="Medicines",
                record_id=medicine.id,
                description=f"Reactivated medicine in catalog: {medicine.name} ({medicine.medicine_code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error activating medicine: {e}")
            return False, "An error occurred."

    def search_medicines_paginated(self, query=None, status=None, page=1, per_page=20):
        """Searches catalog by code, name, and generic name."""
        q = self.session.query(Medicine)
        
        if status:
            q = q.filter(Medicine.status == status)
            
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Medicine.name.ilike(clean_q),
                Medicine.generic_name.ilike(clean_q),
                Medicine.medicine_code.ilike(clean_q),
                Medicine.notes.ilike(clean_q)
            ))
            
        return q.order_by(Medicine.name.asc()).paginate(page=page, per_page=per_page, error_out=False)


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
