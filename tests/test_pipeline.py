import pytest
from app.pipelines.ingestion import Ingestor
from app.pipelines.validation import Validator
from app.pipelines.cleaning import Cleaner
from app.pipelines.transformation import Transformer
from app.pipelines.engine import PipelineEngine
from app.models.pipeline import Pipeline
from app.models.patient import Patient

def test_ingestion_csv_string():
    """Tests that Ingestor correctly reads raw CSV string contents into dictionaries."""
    csv_content = """first_name,last_name,dob,gender,phone
Jane,Doe,1990-05-12,Female,+1234567
John,Smith,1985-02-14,Male,+7654321"""
    
    records = Ingestor.ingest_raw_string(csv_content, "csv")
    assert len(records) == 2
    assert records[0]["first_name"] == "Jane"
    assert records[1]["last_name"] == "Smith"

def test_cleaner_deduplication():
    """Tests that Cleaner.remove_duplicates drops duplicate rows using Pandas."""
    records = [
        {"first_name": "John", "last_name": "Smith", "dob": "1980-01-01", "val": 10},
        {"first_name": "John", "last_name": "Smith", "dob": "1980-01-01", "val": 20}, # Duplicate
        {"first_name": "Jane", "last_name": "Doe", "dob": "1985-01-01", "val": 30}
    ]
    
    unique_keys = ["first_name", "last_name", "dob"]
    deduped = Cleaner.remove_duplicates(records, unique_keys)
    assert len(deduped) == 2
    assert deduped[0]["val"] == 10  # Keeps first

def test_transformer_metric_conversions(app, db):
    """Tests metric transformation rules like temperature Fahrenheit-to-Celsius and weight lbs-to-kg."""
    transformer = Transformer(db.session)
    
    # Fahrenheit conversion
    vital_f = {"measurement_type": "Temperature", "value": 98.6, "unit": "F"}
    trans_f = transformer.transform_vital(vital_f)
    assert trans_f["value"] == 37.0
    assert trans_f["unit"] == "C"
    
    # Celsius (no conversion)
    vital_c = {"measurement_type": "Temperature", "value": 36.8, "unit": "C"}
    trans_c = transformer.transform_vital(vital_c)
    assert trans_c["value"] == 36.8
    assert trans_c["unit"] == "C"
    
    # lbs conversion
    weight_lbs = {"measurement_type": "Weight", "value": 150.0, "unit": "lbs"}
    trans_lbs = transformer.transform_vital(weight_lbs)
    assert trans_lbs["value"] == 68.0 # 150 * 0.45359...
    assert trans_lbs["unit"] == "kg"

def test_pipeline_engine_run(app, db, seed_test_data):
    """Tests the PipelineEngine end-to-end processing execution loop."""
    # Register a pipeline definition
    pipeline = Pipeline(
        name="Patient Bulk Import Test",
        description="Ingests test patient records.",
        pipeline_type="CSV"
    )
    db.session.add(pipeline)
    db.session.commit()
    
    csv_payload = """first_name,last_name,dob,gender,phone,email,address,blood_group
Mark,Specter,1979-03-09,Male,+44455566,mark@test.com,London St,O+
Invalid DOB,Patient,future-date,Male,+5555,invalid@test.com,,A-"""
    
    engine = PipelineEngine()
    run = engine.run_pipeline(
        pipeline_id=pipeline.id,
        raw_content=csv_payload,
        content_type="csv",
        recorded_by_id=seed_test_data["admin"].id
    )
    
    assert run.status == "Completed"
    assert run.records_processed == 2
    assert run.records_accepted == 1
    assert run.records_rejected == 1
    assert run.error_count == 1
    
    # Confirm Mark Specter was loaded into DB
    loaded = db.session.query(Patient).filter_by(email="mark@test.com").first()
    assert loaded is not None
    assert loaded.first_name == "Mark"
    assert loaded.patient_code.startswith("P-")
