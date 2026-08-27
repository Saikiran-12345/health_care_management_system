import os
import sys
from datetime import date, datetime, timedelta

# Adjust path to import app correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import db, create_app
from app.models import (
    Department, User, Doctor, Patient, Appointment, Medicine, Prescription,
    PrescriptionItem, VitalRecord, MedicalHistory, ICD10Code, DrugInteraction,
    Allergy, Immunization, InsurancePolicy, InsuranceClaim
)

def seed_database():
    """Seeds the database with default clinical data."""
    print("Beginning database seeding process...")
    
    # 1. Seed Departments
    depts = [
        ("General Medicine", "GEN", "Primary health care services, checkups, and wellness advice."),
        ("Cardiology", "CARD", "Heart conditions, vascular disease care, and cardiovascular health."),
        ("Neurology", "NEUR", "Brain, spinal cord disorders, nerve disease treatments."),
        ("Pediatrics", "PEDI", "Infant, child, and adolescent clinical medicine care."),
        ("Orthopedics", "ORTH", "Musculoskeletal system, bone injury care, and joint surgery.")
    ]
    
    dept_objs = {}
    for name, code, desc in depts:
        dept = db.session.query(Department).filter_by(code=code).first()
        if not dept:
            dept = Department(name=name, code=code, description=desc)
            db.session.add(dept)
        dept_objs[code] = dept
        
    db.session.flush() # Flush to populate IDs
    
    # 2. Seed Users & Logins
    users = [
        ("System Administrator", "admin@careflow.com", "AdminPassword123", "Administrator"),
        ("Receptionist Staff", "receptionist@careflow.com", "ReceptionistPassword123", "Receptionist"),
        ("Dr. Alice Smith", "doctor1@careflow.com", "DoctorPassword123", "Doctor"),
        ("Dr. Bob Jones", "doctor2@careflow.com", "DoctorPassword123", "Doctor"),
        ("Charlie Patient", "patient@careflow.com", "PatientPassword123", "Patient")
    ]
    
    user_objs = {}
    for name, email, pw, role in users:
        u = db.session.query(User).filter_by(email=email).first()
        if not u:
            u = User(name=name, email=email, password=pw, role=role)
            db.session.add(u)
        user_objs[email] = u
        
    db.session.flush()
    
    # 3. Seed Doctor Profiles
    docs = [
        ("Dr. Alice Smith", "doctor1@careflow.com", "+12345678", "Cardiology", "CARD", "LIC-10001", {"Monday": ["09:00-17:00"], "Wednesday": ["09:00-17:00"]}),
        ("Dr. Bob Jones", "doctor2@careflow.com", "+87654321", "Pediatrics", "PEDI", "LIC-20002", {"Tuesday": ["09:00-17:00"], "Thursday": ["09:00-17:00"]})
    ]
    
    doc_objs = {}
    for name, email, phone, spec, dept_code, lic, avail in docs:
        d = db.session.query(Doctor).filter_by(license_reference=lic).first()
        if not d:
            d = Doctor(
                name=name,
                email=email,
                phone=phone,
                specialization=spec,
                department_id=dept_objs[dept_code].id,
                license_reference=lic,
                availability=avail,
                user_id=user_objs[email].id
            )
            db.session.add(d)
        doc_objs[lic] = d
        
    db.session.flush()
    
    # 4. Seed Medicines Catalog
    from app.utils.medicines_data import PRELOADED_MEDICINES
    med_objs = {}
    for item in PRELOADED_MEDICINES:
        code = item["medicine_code"]
        m = db.session.query(Medicine).filter_by(medicine_code=code).first()
        if not m:
            m = Medicine(
                medicine_code=code,
                name=item["name"],
                generic_name=item["generic_name"],
                dosage_description=item["dosage_description"],
                form=item["form"],
                notes=item["notes"]
            )
            db.session.add(m)
        med_objs[code] = m
        
    db.session.flush()
    
    # 5. Seed Patient Demographics
    patients = [
        ("Charlie", "Patient", date(1985, 5, 20), "Male", "+111222333", "patient@careflow.com", "123 Main St, London", "O+", "Jane Patient", "+444555", "Spouse"),
        ("Diana", "Prince", date(1990, 8, 12), "Female", "+999888777", "diana@example.com", "Themyscira Island", "AB-", "Steve Trevor", "+111222", "Friend")
    ]
    
    pat_objs = {}
    for f_name, l_name, dob, gen, phone, email, addr, bg, ename, ephone, erel in patients:
        p = db.session.query(Patient).filter_by(email=email).first()
        if not p:
            p = Patient(
                first_name=f_name,
                last_name=l_name,
                dob=dob,
                gender=gen,
                phone=phone,
                email=email,
                address=addr,
                blood_group=bg,
                emergency_name=ename,
                emergency_phone=ephone,
                emergency_rel=erel,
                user_id=user_objs[email].id if email in user_objs else None
            )
            # Generate patient code sequentially
            p.patient_code = "P-10001" if email == "patient@careflow.com" else "P-10002"
            db.session.add(p)
        pat_objs[email] = p
        
    db.session.flush()
    
    # 6. Seed Appointments
    appt_date = date.today() + timedelta(days=2) # 2 days from now
    appt = db.session.query(Appointment).filter_by(
        patient_id=pat_objs["patient@careflow.com"].id,
        doctor_id=doc_objs["LIC-10001"].id,
        appointment_date=appt_date
    ).first()
    
    if not appt:
        appt = Appointment(
            patient_id=pat_objs["patient@careflow.com"].id,
            doctor_id=doc_objs["LIC-10001"].id,
            department_id=dept_objs["CARD"].id,
            appointment_date=appt_date,
            time_slot="10:00-10:30",
            reason="Routine cardiovascular wellness follow-up",
            notes="Patient reports occasional fatigue during checkups."
        )
        db.session.add(appt)
        
    # 7. Seed Vitals
    v1 = db.session.query(VitalRecord).filter_by(
        patient_id=pat_objs["patient@careflow.com"].id,
        measurement_type="Weight"
    ).first()
    if not v1:
        # Weight
        v_w = VitalRecord(
            patient_id=pat_objs["patient@careflow.com"].id,
            measurement_type="Weight",
            value=82.4,
            unit="kg",
            recorded_date=datetime.utcnow() - timedelta(days=5),
            recorded_by_id=user_objs["doctor1@careflow.com"].id
        )
        # Temp
        v_t = VitalRecord(
            patient_id=pat_objs["patient@careflow.com"].id,
            measurement_type="Temperature",
            value=36.7,
            unit="C",
            recorded_date=datetime.utcnow() - timedelta(days=5),
            recorded_by_id=user_objs["doctor1@careflow.com"].id
        )
        # SystolicBP
        v_sb = VitalRecord(
            patient_id=pat_objs["patient@careflow.com"].id,
            measurement_type="SystolicBP",
            value=122.0,
            unit="mmHg",
            recorded_date=datetime.utcnow() - timedelta(days=5),
            recorded_by_id=user_objs["doctor1@careflow.com"].id
        )
        # DiastolicBP
        v_db = VitalRecord(
            patient_id=pat_objs["patient@careflow.com"].id,
            measurement_type="DiastolicBP",
            value=81.0,
            unit="mmHg",
            recorded_date=datetime.utcnow() - timedelta(days=5),
            recorded_by_id=user_objs["doctor1@careflow.com"].id
        )
        db.session.add_all([v_w, v_t, v_sb, v_db])
        
    # 8. Seed Medical History Conditions
    c1 = db.session.query(MedicalHistory).filter_by(
        patient_id=pat_objs["patient@careflow.com"].id,
        condition_name="Mild Hypertension"
    ).first()
    if not c1:
        c1 = MedicalHistory(
            patient_id=pat_objs["patient@careflow.com"].id,
            condition_name="Mild Hypertension",
            diagnosed_date=date(2025, 4, 15),
            status="Active",
            recorded_by_id=user_objs["doctor1@careflow.com"].id,
            notes="Monitor blood pressure vitals trends closely."
        )
        db.session.add(c1)
        
    # 9. Seed ICD-10 Codes
    seeded_ic = 0
    for c in ICD10Code.get_preloaded_codes():
        exists = db.session.query(ICD10Code).filter_by(code=c["code"]).first()
        if not exists:
            code_obj = ICD10Code(code=c["code"], description=c["description"], category=c["category"])
            db.session.add(code_obj)
            seeded_ic += 1
    if seeded_ic > 0:
        print(f"Seeded {seeded_ic} ICD-10 diagnostic codes.")

    # 10. Seed Drug Interactions
    seeded_ddi = 0
    for ddi in DrugInteraction.get_preloaded_interactions():
        med_a = db.session.query(Medicine).filter_by(medicine_code=ddi["med_a_code"]).first()
        med_b = db.session.query(Medicine).filter_by(medicine_code=ddi["med_b_code"]).first()
        if med_a and med_b:
            exists = db.session.query(DrugInteraction).filter_by(medicine_a_id=med_a.id, medicine_b_id=med_b.id).first()
            if not exists:
                di = DrugInteraction(
                    medicine_a_id=med_a.id,
                    medicine_b_id=med_b.id,
                    severity=ddi["severity"],
                    description=ddi["description"]
                )
                db.session.add(di)
                seeded_ddi += 1
    if seeded_ddi > 0:
        print(f"Seeded {seeded_ddi} drug-to-drug interactions.")

    # 11. Seed Patient Allergies
    charlie_pat = pat_objs["patient@careflow.com"]
    a1 = db.session.query(Allergy).filter_by(patient_id=charlie_pat.id, substance="Penicillin").first()
    if not a1:
        a1 = Allergy(
            patient_id=charlie_pat.id,
            allergy_type="Drug",
            substance="Penicillin",
            severity="Severe",
            reaction_details="Causes skin rash, hives, and mild throat swelling."
        )
        db.session.add(a1)

    # 12. Seed Patient Immunizations
    imm1 = db.session.query(Immunization).filter_by(patient_id=charlie_pat.id, code="COVID-19").first()
    if not imm1:
        imm1 = Immunization(
            patient_id=charlie_pat.id,
            vaccine_name="COVID-19 Pfizer Comirnaty",
            code="COVID-19",
            date_administered=date(2025, 11, 10),
            dosage="0.5 mL",
            batch_number="B-77662A",
            notes="Left deltoid injection. Well tolerated."
        )
        db.session.add(imm1)

    # 13. Seed Patient Insurance Policy
    pol1 = db.session.query(InsurancePolicy).filter_by(patient_id=charlie_pat.id, provider_name="Blue Cross").first()
    if not pol1:
        pol1 = InsurancePolicy(
            patient_id=charlie_pat.id,
            provider_name="Blue Cross Blue Shield",
            policy_number="POL-99881122",
            expiry_date=date(2027, 12, 31),
            coverage_details="$20 co-pay for primary care visits, $100 co-pay for specialized consultations, excludes cosmetic surgeries."
        )
        db.session.add(pol1)
        
    # Commit all seeds
    db.session.commit()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_database()
