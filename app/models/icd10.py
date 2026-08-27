from app import db
from app.models.base import BaseModel
from app.utils.icd10_data import PRELOADED_ICD10_CODES

class ICD10Code(BaseModel):
    """ICD10Code Model representing standard diagnosis codes."""
    __tablename__ = "icd10_codes"
    
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100), nullable=False)

    def __repr__(self):
        return f"<ICD10Code {self.code}: {self.description[:30]}>"

    @staticmethod
    def get_preloaded_codes():
        """Returns a comprehensive set of ICD-10-CM codes for seeding clinical directories."""
        return PRELOADED_ICD10_CODES
