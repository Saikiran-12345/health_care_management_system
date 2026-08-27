import pytest
from datetime import date, datetime, timedelta
from app.services.queue_service import QueueService
from app.services.insurance_service import InsuranceService
from app.models import DoctorShift, DoctorLeave, Appointment

def test_triage_queue_management_and_wait_times(app, db, seed_test_data):
    """Verifies waitlist check-ins, consultation calls, discharges, and wait time computations."""
    queue_service = QueueService()
    pat_id = seed_test_data["patient"].id
    admin_id = seed_test_data["admin"].id

    # 1. Check in a patient
    entry, err = queue_service.check_in_patient(
        patient_id=pat_id,
        triage_priority="Urgent",
        notes="Patient reports high fever.",
        user_id=admin_id
    )
    assert err is None
    assert entry is not None
    assert entry.status == "Waiting"
    assert entry.triage_priority == "Urgent"

    # Verify duplicate check-in is blocked
    _, err_dup = queue_service.check_in_patient(
        patient_id=pat_id,
        triage_priority="Normal",
        user_id=admin_id
    )
    assert err_dup is not None

    # 2. Call the patient (start consult)
    called, err = queue_service.start_consultation(entry.id, user_id=admin_id)
    assert err is None
    assert called.status == "In Consultation"
    assert called.consultation_start_time is not None

    # 3. Discharge the patient
    discharged, err = queue_service.discharge_patient(entry.id, user_id=admin_id)
    assert err is None
    assert discharged.status == "Discharged"
    assert discharged.discharge_time is not None

    # 4. Calculate average wait times (using Pandas under the hood)
    stats = queue_service.calculate_average_wait_times()
    assert stats["total_processed"] == 1
    assert stats["overall_avg_minutes"] >= 0.0


def test_doctor_shifts_and_leaves_overlap(app, db, seed_test_data):
    """Verifies that doctor shift schedules and leave blocks register correctly."""
    doc_id = seed_test_data["doctor"].id
    
    # 1. Add doctor shift
    shift = DoctorShift(
        doctor_id=doc_id,
        weekday="Monday",
        start_time="09:00",
        end_time="17:00"
    )
    db.session.add(shift)
    
    # 2. Add doctor leave block
    leave = DoctorLeave(
        doctor_id=doc_id,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=5),
        reason="Annual Medical Conference"
    )
    db.session.add(leave)
    db.session.commit()
    
    # 3. Adjudicate/Approve leave
    leave.approve()
    assert leave.status == "Approved"
    
    # Verify records present in database
    db_shift = db.session.query(DoctorShift).filter_by(doctor_id=doc_id).first()
    db_leave = db.session.query(DoctorLeave).filter_by(doctor_id=doc_id).first()
    assert db_shift is not None
    assert db_leave is not None


def test_insurance_policy_claims_adjudication(app, db, seed_test_data):
    """Verifies policy records creation, claim submissions, and settlement actions."""
    insurance_service = InsuranceService()
    pat_id = seed_test_data["patient"].id
    doc_id = seed_test_data["doctor"].id
    admin_id = seed_test_data["admin"].id

    # 1. Register an insurance policy
    tomorrow_str = (date.today() + timedelta(days=365)).isoformat()
    policy, err = insurance_service.create_policy(
        patient_id=pat_id,
        provider_name="Blue Shield",
        policy_number="POL-12345",
        expiry_date=tomorrow_str,
        coverage_details="100% copay for standard primary consultation visits",
        user_id=admin_id
    )
    assert err is None
    assert policy is not None
    assert policy.status == "Active"

    # 2. Add completed appointment visit
    appt = Appointment(
        patient_id=pat_id,
        doctor_id=doc_id,
        department_id=seed_test_data["department"].id,
        appointment_date=date.today(),
        time_slot="11:00-11:30",
        reason="Regular checkup visit",
        status="Completed"
    )
    db.session.add(appt)
    db.session.commit()

    # 3. Submit a billing claim
    claim, err = insurance_service.file_claim(
        appointment_id=appt.id,
        policy_id=policy.id,
        amount_billed=120.0,
        user_id=admin_id
    )
    assert err is None
    assert claim is not None
    assert claim.status == "Pending"

    # 4. Adjudicate - Approve claim
    approved_claim, err = insurance_service.adjudicate_claim(
        claim_id=claim.id,
        approved_amount=100.0,
        status="Approved",
        notes="Approved with $20 patient co-pay.",
        user_id=admin_id
    )
    assert err is None
    assert approved_claim.status == "Approved"
    assert approved_claim.amount_approved == 100.0

    # 5. Review aggregates report (Pandas computed)
    aggregates = insurance_service.calculate_claims_aggregates()
    assert aggregates["total_claims"] == 1
    assert aggregates["total_billed"] == 120.0
    assert aggregates["total_approved"] == 100.0
    assert aggregates["approval_ratio"] == 100.0
