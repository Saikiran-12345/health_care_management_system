from app.services.base import BaseService
from app.models.icd10 import ICD10Code
from app.models.audit import AuditLog
from sqlalchemy import or_

class ICD10Service(BaseService):
    """ICD10Service managing ICD-10 diagnosis coding directories."""

    def seed_icd10_codes(self):
        """Seeds the standard ICD-10 codes from the model dictionary if empty."""
        count = self.session.query(ICD10Code).count()
        if count > 0:
            return 0, "Already seeded."

        codes = ICD10Code.get_preloaded_codes()
        seeded = 0
        for c in codes:
            code_obj = ICD10Code(
                code=c["code"],
                description=c["description"],
                category=c["category"]
            )
            self.session.add(code_obj)
            seeded += 1
        
        self.session.commit()
        return seeded, f"Successfully seeded {seeded} ICD-10 codes."

    def get_code_by_id(self, code_id):
        """Fetches a code by primary key ID."""
        return self.session.query(ICD10Code).filter_by(id=code_id).first()

    def get_code_by_string(self, code_str):
        """Fetches a code by exact matching string (e.g. 'I10')."""
        return self.session.query(ICD10Code).filter_by(code=code_str.upper().strip()).first()

    def search_codes_paginated(self, query=None, category=None, status="Active", page=1, per_page=15):
        """Search and paginate through diagnostic codes catalog."""
        q = self.session.query(ICD10Code)
        
        if status and hasattr(ICD10Code, "status"):
            q = q.filter(ICD10Code.status == status)
            
        if category:
            q = q.filter(ICD10Code.category == category)
            
        if query:
            query_clean = f"%{query.strip()}%"
            q = q.filter(
                or_(
                    ICD10Code.code.like(query_clean),
                    ICD10Code.description.like(query_clean),
                    ICD10Code.category.like(query_clean)
                )
            )
            
        # Order sequentially by code prefix
        q = q.order_by(ICD10Code.code.asc())
        return q.paginate(page=page, per_page=per_page, error_out=False)

    def get_categories(self):
        """Fetches unique categories list for filter dropdowns."""
        rows = self.session.query(ICD10Code.category).distinct().all()
        return [r[0] for r in rows if r[0]]

    def create_code(self, code, description, category, status="Active", user_id=None):
        """Allows manual registration of custom codes."""
        code = code.upper().strip()
        
        # Check duplicate
        exists = self.get_code_by_string(code)
        if exists:
            return None, f"ICD-10 Code '{code}' already exists in catalog."
            
        code_kwargs = {
            "code": code,
            "description": description,
            "category": category
        }
        if hasattr(ICD10Code, "status"):
            code_kwargs["status"] = status
            
        code_obj = ICD10Code(**code_kwargs)
        self.add(code_obj)
        self.commit()
        
        # Security audit log
        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="ICD10",
            record_id=code_obj.id,
            description=f"Manually registered ICD-10 Code: {code_obj.code} ({code_obj.description[:30]})"
        )
        self.add(log)
        self.commit()
        
        return code_obj, None
