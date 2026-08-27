import pytest
from datetime import date
from app.services.allergy_service import AllergyService
from app.services.lab_order_service import LabOrderService
from app.models.medicine import Medicine
from app.models.drug_interaction import DrugInteraction

def test_patient_allergy_creation_and_conflict(app, db, seed_test_data):
    """Verifies that allergy logs register correctly and flag conflicts during prescription validation."""
    allergy_service = AllergyService()
    pat_id = seed_test_data["patient"].id
    
    # 1. Log a new allergy to Penicillin
    allergy, err = allergy_service.create_allergy(
        patient_id=pat_id,
        allergy_type="Drug",
        substance="Penicillin",
        severity="Severe",
        reaction_details="Anaphylactic shock risk",
        user_id=seed_test_data["admin"].id
    )
    assert err is None
    assert allergy is not None
    assert allergy.substance == "Penicillin"
    assert allergy.severity == "Severe"

    # 2. Add Penicillin medicine to database
    penicillin_med = Medicine(
        medicine_code="MED-PEN1",
        name="Penicillin G",
        generic_name="Penicillin Benzathine",
        dosage_description="1.2M Units",
        form="Injection",
        status="Active"
    )
    db.session.add(penicillin_med)
    
    # Add another non-conflicting medicine (Aspirin)
    aspirin_med = Medicine(
        medicine_code="MED-ASP1",
        name="Aspirin",
        generic_name="Acetylsalicylic Acid",
        dosage_description="325mg",
        form="Tablet",
        status="Active"
    )
    db.session.add(aspirin_med)
    db.session.commit()

    # 3. Check allergy conflict for Penicillin (should trigger warning)
    conflict = allergy_service.check_allergy_conflict(pat_id, penicillin_med.id)
    assert conflict is not None
    assert conflict["conflict"] is True
    assert "Penicillin" in conflict["message"]

    # 4. Check allergy conflict for Aspirin (should NOT trigger warning)
    no_conflict = allergy_service.check_allergy_conflict(pat_id, aspirin_med.id)
    assert no_conflict is None


def test_lab_order_abnormality_flagging(app, db, seed_test_data):
    """Verifies that lab result values are checked against typical standard reference ranges and flagged."""
    lab_service = LabOrderService()
    pat_id = seed_test_data["patient"].id
    doc_id = seed_test_data["doctor"].id

    # 1. Create a lab order request
    order, err = lab_service.create_lab_order(
        patient_id=pat_id,
        doctor_id=doc_id,
        test_name="Fasting Blood Glucose Test",
        code="GLUCOSE",
        priority="Routine",
        instructions="Fasting required for 12 hours.",
        user_id=seed_test_data["admin"].id
    )
    assert err is None
    assert order is not None
    assert order.status == "Ordered"

    # 2. Add normal lab result (90 mg/dL, normal is 70.0 - 99.0)
    res_normal, err = lab_service.add_lab_result(
        order_id=order.id,
        parameter_name="Fasting Blood Glucose",
        value=90.0,
        unit="mg/dL",
        remarks="Within normal bounds.",
        user_id=seed_test_data["admin"].id
    )
    assert err is None
    assert res_normal.is_abnormal is False
    assert order.status == "Completed"

    # 3. Add abnormal lab result (150 mg/dL, triggers abnormal flag)
    res_abnormal, err = lab_service.add_lab_result(
        order_id=order.id,
        parameter_name="Fasting Blood Glucose",
        value=150.0,
        unit="mg/dL",
        remarks="Elevated glucose levels.",
        user_id=seed_test_data["admin"].id
    )
    assert err is None
    assert res_abnormal.is_abnormal is True


def test_drug_to_drug_interaction_checks(app, db, seed_test_data):
    """Verifies that drug-to-drug interactions (DDI) are registered and identified successfully."""
    # 1. Seed two medicines
    med_a = Medicine(
        medicine_code="MED-DDI-A",
        name="Sildenafil",
        generic_name="Sildenafil Citrate",
        dosage_description="50mg",
        form="Tablet",
        status="Active"
    )
    med_b = Medicine(
        medicine_code="MED-DDI-B",
        name="Nitroglycerin",
        generic_name="Nitroglycerin Sublingual",
        dosage_description="0.4mg",
        form="Tablet",
        status="Active"
    )
    db.session.add_all([med_a, med_b])
    db.session.commit()

    # 2. Register a contraindicated interaction between them
    ddi = DrugInteraction(
        medicine_a_id=med_a.id,
        medicine_b_id=med_b.id,
        severity="Contraindicated",
        description="Sildenafil potentiates the hypotensive effects of organic nitrates."
    )
    db.session.add(ddi)
    db.session.commit()

    # 3. Check for interactions
    # Verify forward check
    interaction = db.session.query(DrugInteraction).filter(
        DrugInteraction.medicine_a_id == med_a.id,
        DrugInteraction.medicine_b_id == med_b.id
    ).first()
    assert interaction is not None
    assert interaction.severity == "Contraindicated"
