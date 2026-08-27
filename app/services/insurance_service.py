from app.services.base import BaseService
from app.models.insurance import InsurancePolicy, InsuranceClaim
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.audit import AuditLog
from app.utils.helpers import parse_date
from datetime import date
import pandas as pd

class InsuranceService(BaseService):
    """InsuranceService managing patient policies and claims billing processing."""

    def get_patient_policies(self, patient_id):
        """Fetches active insurance policy cards for a patient."""
        return self.session.query(InsurancePolicy).filter_by(patient_id=patient_id, status="Active").all()

    def get_policy_by_id(self, policy_id):
        """Returns policy by primary key ID."""
        return self.session.query(InsurancePolicy).filter_by(id=policy_id).first()

    def get_claim_by_id(self, claim_id):
        """Returns claim by primary key ID."""
        return self.session.query(InsuranceClaim).filter_by(id=claim_id).first()

    def create_policy(self, patient_id, provider_name, policy_number, expiry_date, coverage_details=None, user_id=None):
        """Registers a new patient insurance policy coverage."""
        provider_name = provider_name.strip()
        policy_number = policy_number.strip()
        
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."
            
        if not provider_name or not policy_number:
            return None, "Provider name and policy number are required."
            
        exp_parsed = parse_date(expiry_date)
        if not exp_parsed:
            return None, "Invalid expiry date format."
            
        if exp_parsed <= date.today():
            return None, "Policy expiry date cannot be in the past."

        # Prevent duplicate active policy for same provider + policy number
        exists = self.session.query(InsurancePolicy).filter_by(
            provider_name=provider_name,
            policy_number=policy_number,
            status="Active"
        ).first()
        if exists:
            return None, f"An active policy '{policy_number}' under '{provider_name}' already exists."

        policy = InsurancePolicy(
            patient_id=patient_id,
            provider_name=provider_name,
            policy_number=policy_number,
            expiry_date=exp_parsed,
            coverage_details=coverage_details
        )
        self.add(policy)
        self.commit()

        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="Insurance",
            record_id=policy.id,
            description=f"Created insurance policy {policy_number} ({provider_name}) for patient {pat.patient_code}"
        )
        self.add(log)
        self.commit()

        return policy, None

    def file_claim(self, appointment_id, policy_id, amount_billed, user_id=None):
        """Files a new billing claim for a completed appointment visit."""
        appt = self.session.query(Appointment).filter_by(id=appointment_id).first()
        if not appt:
            return None, "Appointment record not found."
            
        policy = self.get_policy_by_id(policy_id)
        if not policy:
            return None, "Insurance policy not found."
            
        if policy.status != "Active":
            return None, "Selected insurance policy is inactive."
            
        if amount_billed <= 0:
            return None, "Billed amount must be positive."

        # Prevent duplicate claim for same appointment
        exists = self.session.query(InsuranceClaim).filter_by(appointment_id=appointment_id).first()
        if exists:
            return None, f"A billing claim has already been filed for appointment ID {appointment_id}."

        claim = InsuranceClaim(
            appointment_id=appointment_id,
            policy_id=policy_id,
            amount_billed=amount_billed,
            status="Pending"
        )
        self.add(claim)
        self.commit()

        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="InsuranceClaims",
            record_id=claim.id,
            description=f"Filed claim ID {claim.id} for amount {amount_billed} on appt {appointment_id}"
        )
        self.add(log)
        self.commit()

        return claim, None

    def adjudicate_claim(self, claim_id, approved_amount, status, notes=None, user_id=None):
        """Processes and approves/denies an insurance billing claim."""
        claim = self.get_claim_by_id(claim_id)
        if not claim:
            return None, "Claim record not found."
            
        if claim.status != "Pending":
            return None, "Claim has already been processed."
            
        if status not in ["Approved", "Denied"]:
            return None, "Adjudication status must be Approved or Denied."

        if status == "Approved":
            if approved_amount < 0 or approved_amount > claim.amount_billed:
                return None, "Approved amount must be between 0 and the billed limit."
            claim.approve(approved_amount)
        else:
            claim.deny(notes or "Claim requirements not met.")

        claim.notes = notes
        self.commit()

        log = AuditLog(
            user_id=user_id,
            action="UPDATE",
            module="InsuranceClaims",
            record_id=claim_id,
            description=f"Adjudicated claim ID {claim_id}. Status: {status}. Approved: {claim.amount_approved}"
        )
        self.add(log)
        self.commit()

        return claim, None

    def search_claims_paginated(self, query=None, status=None, page=1, per_page=15):
        """Paginated search for claims directories."""
        q = self.session.query(InsuranceClaim)
        if status:
            q = q.filter(InsuranceClaim.status == status)
            
        if query:
            query_clean = f"%{query.strip()}%"
            # Join policies and patients to search by provider/name
            q = q.join(InsurancePolicy).join(Patient).filter(
                (InsurancePolicy.provider_name.like(query_clean)) |
                (InsurancePolicy.policy_number.like(query_clean)) |
                (Patient.first_name.like(query_clean)) |
                (Patient.last_name.like(query_clean))
            )
            
        q = q.order_by(InsuranceClaim.id.desc())
        return q.paginate(page=page, per_page=per_page, error_out=False)

    def calculate_claims_aggregates(self):
        """Calculates claim totals, approval rates, and averages using Pandas."""
        claims = self.session.query(InsuranceClaim).all()
        if not claims:
            return {
                "total_claims": 0,
                "total_billed": 0.0,
                "total_approved": 0.0,
                "approval_ratio": 0.0
            }
            
        # Build Pandas DataFrame
        data = []
        for c in claims:
            data.append({
                "billed": c.amount_billed,
                "approved": c.amount_approved,
                "status": c.status
            })
            
        df = pd.DataFrame(data)
        
        total_billed = float(df["billed"].sum())
        total_approved = float(df["approved"].sum())
        
        approved_count = len(df[df["status"] == "Approved"])
        total_claims = len(df)
        ratio = (approved_count / total_claims * 100.0) if total_claims > 0 else 0.0
        
        return {
            "total_claims": total_claims,
            "total_billed": round(total_billed, 2),
            "total_approved": round(total_approved, 2),
            "approval_ratio": round(ratio, 1)
        }
