import pytest
from datetime import date
from app.services.patient_service import PatientService
from app.models.patient import Patient

def test_patient_code_sequence(app, db, seed_test_data):
    """Verifies that PatientService assigns sequential unique codes starting from P-10001."""
    service = PatientService()
    
    # Existing P-10001 is seeded. Next should be P-10002.
    next_code = service.generate_next_patient_code()
    assert next_code == "P-10002"
    
    # Create new patient
    pat, err = service.create_patient(
        first_name="Alice",
        last_name="Wonder",
        dob="1995-12-05",
        gender="Female",
        phone="+1234567890",
        email="alice@test.com"
    )
    assert err is None
    assert pat.patient_code == "P-10002"

def test_patient_invalid_validations(app, db):
    """Tests input validations for create_patient."""
    service = PatientService()
    
    # Future DOB
    pat, err = service.create_patient(
        first_name="Alice", last_name="Wonder", dob="3000-01-01", gender="Female", phone="+1234567890"
    )
    assert pat is None
    assert "cannot be in the future" in err
    
    # Invalid Email format
    pat, err = service.create_patient(
        first_name="Alice", last_name="Wonder", dob="1995-01-01", gender="Female", phone="+1234567890", email="invalid-email"
    )
    assert pat is None
    assert "Invalid email address format" in err

def test_get_patient_history_timeline(app, db, seed_test_data):
    """Verifies that patient history compiles appointments, consults, and vitals chronologically."""
    service = PatientService()
    pat_id = seed_test_data["patient"].id
    
    # Log some vital signs
    from app.services.vital_service import VitalService
    vital_service = VitalService()
    vital_service.create_vital_record(
        patient_id=pat_id,
        measurement_type="Weight",
        value=75.6,
        unit="kg",
        recorded_date="2026-08-25 10:00:00",
        recorded_by_id=seed_test_data["doctor"].user_id
    )
    
    # Fetch timeline
    timeline = service.get_patient_history(pat_id)
    assert len(timeline) >= 1
    # Check vital is in timeline
    v_events = [e for e in timeline if e["type"] == "Vital"]
    assert len(v_events) == 1
    assert v_events[0]["label"] == "Vitals Logged - Weight"
    assert "75.6 kg" in v_events[0]["detail"]
