from app.services.base import BaseService
from app.models.allergy import Allergy
from app.models.patient import Patient
from app.models.medicine import Medicine
from app.models.audit import AuditLog

class AllergyService(BaseService):
    """AllergyService managing patient allergies and prescription conflicts."""

    def get_patient_allergies(self, patient_id, status="Active"):
        """Fetches active allergies for a specific patient chart."""
        q = self.session.query(Allergy).filter_by(patient_id=patient_id)
        if status:
            q = q.filter_by(status=status)
        return q.all()

    def get_allergy_by_id(self, allergy_id):
        """Fetches allergy record by primary key."""
        return self.session.query(Allergy).filter_by(id=allergy_id).first()

    def create_allergy(self, patient_id, allergy_type, substance, severity, reaction_details=None, user_id=None):
        """Logs a new patient allergy with validations."""
        substance = substance.strip()
        allergy_type = allergy_type.strip()
        
        # Verify patient exists
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."
            
        if not substance or not allergy_type:
            return None, "Allergy substance and type are required."
            
        if severity not in ["Mild", "Moderate", "Severe", "Life-Threatening"]:
            return None, "Invalid severity level classification."

        # Prevent duplicate active allergy for same substance
        exists = self.session.query(Allergy).filter_by(
            patient_id=patient_id, 
            substance=substance,
            status="Active"
        ).first()
        if exists:
            return None, f"Allergy to '{substance}' is already logged as active for this patient."

        allergy = Allergy(
            patient_id=patient_id,
            allergy_type=allergy_type,
            substance=substance,
            severity=severity,
            reaction_details=reaction_details,
            status="Active"
        )
        self.add(allergy)
        self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="Allergies",
            record_id=allergy.id,
            description=f"Added allergy to {substance} ({severity}) for patient code {pat.patient_code}"
        )
        self.add(log)
        self.commit()

        return allergy, None

    def update_allergy(self, allergy_id, severity, reaction_details=None, status="Active", user_id=None):
        """Updates allergy details or marks resolved."""
        allergy = self.get_allergy_by_id(allergy_id)
        if not allergy:
            return None, "Allergy record not found."
            
        if severity not in ["Mild", "Moderate", "Severe", "Life-Threatening"]:
            return None, "Invalid severity level classification."

        allergy.severity = severity
        allergy.reaction_details = reaction_details
        allergy.status = status
        self.commit()

        log = AuditLog(
            user_id=user_id,
            action="UPDATE",
            module="Allergies",
            record_id=allergy.id,
            description=f"Updated allergy details for ID {allergy_id}. Status: {status}"
        )
        self.add(log)
        self.commit()

        return allergy, None

    def check_allergy_conflict(self, patient_id, medicine_id):
        """Checks if a medicine brand/generic name conflicts with active patient allergies."""
        med = self.session.query(Medicine).filter_by(id=medicine_id).first()
        if not med:
            return None
            
        active_allergies = self.get_patient_allergies(patient_id, status="Active")
        
        for allergy in active_allergies:
            sub = allergy.substance.lower().strip()
            
            # Check brand name or generic name matches allergy substance
            if (sub in med.name.lower()) or (sub in med.generic_name.lower()):
                return {
                    "conflict": True,
                    "allergy_id": allergy.id,
                    "substance": allergy.substance,
                    "severity": allergy.severity,
                    "reaction_details": allergy.reaction_details,
                    "message": f"Conflict detected! Patient is allergic to '{allergy.substance}' ({allergy.severity} reaction: {allergy.reaction_details or 'None'}). This conflicts with '{med.name}' ({med.generic_name})."
                }
                
        return None
