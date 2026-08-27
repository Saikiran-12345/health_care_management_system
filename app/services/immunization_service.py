from app.services.base import BaseService
from app.models.immunization import Immunization
from app.models.patient import Patient
from app.models.audit import AuditLog
from app.utils.helpers import parse_date

class ImmunizationService(BaseService):
    """ImmunizationService managing patient vaccination ledger files."""

    def get_patient_immunizations(self, patient_id):
        """Fetches immunization history for a specific patient chart."""
        return self.session.query(Immunization).filter_by(patient_id=patient_id).order_by(Immunization.date_administered.desc()).all()

    def get_immunization_by_id(self, imm_id):
        """Fetches vaccination record by primary key."""
        return self.session.query(Immunization).filter_by(id=imm_id).first()

    def record_immunization(self, patient_id, vaccine_name, code, date_administered, dosage=None, batch_number=None, status="Completed", notes=None, user_id=None):
        """Logs a new patient vaccination record."""
        vaccine_name = vaccine_name.strip()
        code = code.upper().strip()
        
        # Verify patient exists
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."
            
        if not vaccine_name or not code:
            return None, "Vaccine name and code are required."
            
        date_parsed = parse_date(date_administered)
        if not date_parsed:
            return None, "Invalid date format."

        immunization = Immunization(
            patient_id=patient_id,
            vaccine_name=vaccine_name,
            code=code,
            date_administered=date_parsed,
            dosage=dosage,
            batch_number=batch_number,
            status=status,
            notes=notes
        )
        self.add(immunization)
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="Immunizations",
            record_id=immunization.id,
            description=f"Logged vaccine {code} ({vaccine_name}) for patient {pat.patient_code}"
        )
        self.add(log)
        self.commit()

        return immunization, None

    def delete_immunization(self, imm_id, user_id=None):
        """Removes a vaccination record from the history ledger."""
        imm = self.get_immunization_by_id(imm_id)
        if not imm:
            return False, "Record not found."
            
        pat = imm.patient
        self.delete(imm)
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="DELETE",
            module="Immunizations",
            record_id=imm_id,
            description=f"Deleted vaccine record ID {imm_id} from patient {pat.patient_code if pat else 'Unknown'}"
        )
        self.add(log)
        self.commit()
        return True, None
