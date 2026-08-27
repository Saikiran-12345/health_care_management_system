import pytest
from datetime import date, datetime, timedelta
from app.services.appointment_service import AppointmentService
from app.services.backup_service import BackupService
from app.models.appointment import Appointment

def test_appointment_booking_conflicts(app, db, seed_test_data):
    """Tests that AppointmentService blocks scheduling conflicts on same doctor, date, and slot."""
    service = AppointmentService()
    
    pat_id = seed_test_data["patient"].id
    doc_id = seed_test_data["doctor"].id
    dept_id = seed_test_data["department"].id
    appt_date = date.today() + timedelta(days=1)
    slot = "14:00-14:30"
    
    # 1. Schedule first appointment
    appt1, err1 = service.create_appointment(
        patient_id=pat_id,
        doctor_id=doc_id,
        department_id=dept_id,
        appointment_date=appt_date,
        time_slot=slot,
        reason="Checkup consultation"
    )
    assert err1 is None
    assert appt1 is not None
    
    # 2. Try booking another patient for same doctor, date, slot -> Should fail conflict check
    # Create another patient first
    from app.services.patient_service import PatientService
    pat_service = PatientService()
    pat2, _ = pat_service.create_patient(
        first_name="Jane", last_name="Two", dob="1992-06-18", gender="Female", phone="+1234567890"
    )
    
    appt2, err2 = service.create_appointment(
        patient_id=pat2.id,
        doctor_id=doc_id,
        department_id=dept_id,
        appointment_date=appt_date,
        time_slot=slot,
        reason="Second appointment"
    )
    assert appt2 is None
    assert "already booked" in err2

def test_appointment_reschedule_counter(app, db, seed_test_data):
    """Verifies that rescheduling increments the rescheduled_counter correctly."""
    service = AppointmentService()
    
    pat_id = seed_test_data["patient"].id
    doc_id = seed_test_data["doctor"].id
    dept_id = seed_test_data["department"].id
    appt_date = date.today() + timedelta(days=1)
    
    appt, _ = service.create_appointment(
        patient_id=pat_id,
        doctor_id=doc_id,
        department_id=dept_id,
        appointment_date=appt_date,
        time_slot="09:00-09:30",
        reason="Initial scheduling"
    )
    assert appt.rescheduled_counter == 0
    
    # Reschedule
    new_date = appt_date + timedelta(days=1)
    updated, err = service.reschedule_appointment(
        appointment_id=appt.id,
        appointment_date=new_date,
        time_slot="10:00-10:30"
    )
    assert err is None
    assert updated.rescheduled_counter == 1
    assert updated.appointment_date == new_date
    assert updated.time_slot == "10:00-10:30"

def test_database_backup_restore(app, db, seed_test_data):
    """Verifies that BackupService dumps state to JSON and restores it successfully."""
    backup_service = BackupService()
    
    # Run creation backup
    filename, err = backup_service.create_backup(user_id=seed_test_data["admin"].id)
    assert err is None
    assert filename.startswith("backup_")
    
    # Let's count records in patients before wipe
    from app.models.patient import Patient
    initial_count = db.session.query(Patient).count()
    assert initial_count > 0
    
    # Trigger restore
    restored, rest_err = backup_service.restore_backup(filename, user_id=seed_test_data["admin"].id)
    assert rest_err is None
    assert restored is True
    
    # Confirm count is same
    after_restore_count = db.session.query(Patient).count()
    assert after_restore_count == initial_count
    
    # Clean up file
    backup_service.delete_backup(filename)
