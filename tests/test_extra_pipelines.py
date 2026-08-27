import pytest
from app.pipelines.engine import PipelineEngine
from app.models.pipeline import Pipeline
from app.models.lab_order import LabOrder
from app.models.lab_result import LabResult
from app.models.allergy import Allergy

def test_lab_results_ingestion_pipeline(app, db, seed_test_data):
    """Verifies that the lab results ingestion pipeline successfully validates and loads data."""
    # 1. Register a diagnostic lab order in database
    pat_id = seed_test_data["patient"].id
    doc_id = seed_test_data["doctor"].id
    
    order = LabOrder(
        patient_id=pat_id,
        doctor_id=doc_id,
        test_name="Fasting Blood Glucose Test",
        code="GLUCOSE",
        priority="Routine",
        status="Ordered"
    )
    db.session.add(order)
    db.session.commit()
    order_id = order.id

    # 2. Define a mock CSV raw payload representing lab result parameters
    csv_payload = f"""lab_order_id,parameter_name,value,unit
{order_id},Fasting Blood Glucose,85.5,mg/dL
{order_id},Fasting Blood Glucose,95.0,mg/dL
{order_id},Invalid Parameter,,mg/dL
"""

    # 3. Create a Lab Results pipeline registry object
    pipeline = Pipeline(
        name="Ingest Lab Test Results",
        pipeline_type="CSV",
        config={}
    )
    db.session.add(pipeline)
    db.session.commit()

    # 4. Trigger the pipeline run
    engine = PipelineEngine()
    run = engine.run_pipeline(
        pipeline_id=pipeline.id,
        raw_content=csv_payload,
        content_type="csv",
        recorded_by_id=seed_test_data["admin"].id
    )

    # 5. Assertions
    assert run is not None
    assert run.status == "Completed"
    assert run.records_processed == 2
    # 2 valid rows (deduped based on lab_order_id + parameter_name, so actually 1 unique valid row is processed, 1 invalid row rejected)
    # Deduplication drops Fasting Glucose 95.0 because Fasting Glucose 85.5 is first.
    # Therefore, 1 unique Fasting Glucose is processed (accepted) and 1 invalid row (missing value) is rejected.
    assert run.records_accepted == 1
    assert run.records_rejected == 1

    # Verify database loader results
    db_results = db.session.query(LabResult).filter_by(lab_order_id=order_id).all()
    assert len(db_results) == 1
    assert db_results[0].parameter_name == "Fasting Blood Glucose"
    assert db_results[0].value == 85.5
    assert db_results[0].is_abnormal is False


def test_allergies_ingestion_pipeline(app, db, seed_test_data):
    """Verifies that the patient allergies ingestion pipeline correctly validates, transforms, and inserts records."""
    pat_code = seed_test_data["patient"].patient_code
    
    # 1. Define allergy CSV payload
    csv_payload = f"""patient_code,allergy_type,substance,severity,reaction_details
{pat_code},Drug,Penicillin,Severe,Throat swelling
{pat_code},Food,Peanuts,Mild,Minor itching hives
{pat_code},Environmental,Pollen,InvalidSeverity,Sneezing
"""

    # 2. Create Allergy pipeline registry
    pipeline = Pipeline(
        name="Import Patient Allergies",
        pipeline_type="CSV",
        config={}
    )
    db.session.add(pipeline)
    db.session.commit()

    # 3. Execute pipeline run
    engine = PipelineEngine()
    run = engine.run_pipeline(
        pipeline_id=pipeline.id,
        raw_content=csv_payload,
        content_type="csv",
        recorded_by_id=seed_test_data["admin"].id
    )

    # 4. Verify outcomes
    assert run.status == "Completed"
    assert run.records_processed == 3
    # 2 valid rows accepted, 1 invalid severity row rejected
    assert run.records_accepted == 2
    assert run.records_rejected == 1

    # Check database load integrity
    db_allergies = db.session.query(Allergy).filter_by(patient_id=seed_test_data["patient"].id).all()
    assert len(db_allergies) == 2
    substances = [a.substance for a in db_allergies]
    assert "Penicillin" in substances
    assert "Peanuts" in substances
