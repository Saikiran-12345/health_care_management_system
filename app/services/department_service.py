from datetime import datetime
from app.services.base import BaseService
from app.models.department import Department
from app.models.audit import AuditLog
from app.utils.helpers import normalize_text
from sqlalchemy import or_

class DepartmentService(BaseService):
    """DepartmentService managing CRUD operations for medical departments."""
    
    def create_department(self, name, code, description=None, status="Active",
                          user_id=None, ip_address=None, user_agent=None):
        """Creates a new Department, verifying code uniqueness."""
        name = normalize_text(name)
        code = code.upper().strip()
        
        if not name or not code:
            return None, "Department name and code are required."
            
        existing_code = self.session.query(Department).filter_by(code=code).first()
        if existing_code:
            return None, f"Department code '{code}' is already registered."
            
        try:
            dept = Department(
                name=name,
                code=code,
                description=description,
                status=status
            )
            self.add(dept)
            self.commit()
            
            # Log action
            log = AuditLog(
                user_id=user_id,
                action="CREATE",
                module="Departments",
                record_id=dept.id,
                description=f"Created department: {dept.name} ({dept.code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return dept, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating department: {e}")
            return None, "An error occurred while creating the department."

    def update_department(self, department_id, name, code, description=None, status="Active",
                          user_id=None, ip_address=None, user_agent=None):
        """Updates department details."""
        dept = self.session.get(Department, department_id)
        if not dept:
            return None, "Department not found."
            
        name = normalize_text(name)
        code = code.upper().strip()
        
        if not name or not code:
            return None, "Department name and code are required."
            
        # Check code conflict
        existing = self.session.query(Department).filter(
            Department.code == code,
            Department.id != department_id
        ).first()
        if existing:
            return None, f"Department code '{code}' is registered to another department."
            
        try:
            old_name = dept.name
            dept.name = name
            dept.code = code
            dept.description = description
            dept.status = status
            dept.updated_at = datetime.utcnow()
            
            self.add(dept)
            
            log = AuditLog(
                user_id=user_id,
                action="UPDATE",
                module="Departments",
                record_id=dept.id,
                description=f"Updated department details for {old_name} ({dept.code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return dept, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating department {department_id}: {e}")
            return None, "An error occurred while updating the department."

    def deactivate_department(self, department_id, user_id=None, ip_address=None, user_agent=None):
        """Soft deactivates a department."""
        dept = self.session.get(Department, department_id)
        if not dept:
            return False, "Department not found."
        try:
            dept.status = "Inactive"
            dept.updated_at = datetime.utcnow()
            self.add(dept)
            
            log = AuditLog(
                user_id=user_id,
                action="DEACTIVATE",
                module="Departments",
                record_id=dept.id,
                description=f"Deactivated department: {dept.name} ({dept.code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error deactivating department {department_id}: {e}")
            return False, "An error occurred."

    def activate_department(self, department_id, user_id=None, ip_address=None, user_agent=None):
        """Re-activates a department."""
        dept = self.session.get(Department, department_id)
        if not dept:
            return False, "Department not found."
        try:
            dept.status = "Active"
            dept.updated_at = datetime.utcnow()
            self.add(dept)
            
            log = AuditLog(
                user_id=user_id,
                action="ACTIVATE",
                module="Departments",
                record_id=dept.id,
                description=f"Reactivated department: {dept.name} ({dept.code})",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error activating department {department_id}: {e}")
            return False, "An error occurred."

    def search_departments_paginated(self, query=None, status=None, page=1, per_page=20):
        """Searches departments by keyword and active status."""
        q = self.session.query(Department)
        
        if status:
            q = q.filter(Department.status == status)
            
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Department.name.ilike(clean_q),
                Department.code.ilike(clean_q),
                Department.description.ilike(clean_q)
            ))
            
        return q.order_by(Department.name.asc()).paginate(page=page, per_page=per_page, error_out=False)
