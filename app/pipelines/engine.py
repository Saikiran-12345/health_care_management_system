from datetime import datetime
from app import db
from app.models import (
    Pipeline, PipelineRun, PipelineError, Patient, Doctor, Appointment,
    VitalRecord, HealthRecord, Prescription, PrescriptionItem, Medicine,
    AuditLog, LabOrder, LabResult, Allergy, DoctorShift
)
from app.pipelines.ingestion import Ingestor
from app.pipelines.validation import Validator
from app.pipelines.cleaning import Cleaner
from app.pipelines.transformation import Transformer
from app.pipelines.data_quality import DataQualityAuditor
from app.pipelines.aggregation import Aggregator
import traceback
import json

class PipelineEngine:
    """PipelineEngine orchestrating Ingestion, Validation, Cleaning, Transformation, and DB Landing."""
    
    def __init__(self):
        self.session = db.session
        self.validator = Validator(self.session)
        self.cleaner = Cleaner()
        self.transformer = Transformer(self.session)

    def run_pipeline(self, pipeline_id, file_path=None, raw_content=None, content_type="csv", recorded_by_id=None):
        """Orchestrates the entire multi-stage batch data pipeline process."""
        pipeline = self.session.get(Pipeline, pipeline_id)
        if not pipeline:
            raise ValueError(f"Pipeline ID {pipeline_id} not found.")
            
        # Create Pipeline Run tracker
        run = PipelineRun(
            pipeline_id=pipeline.id,
            start_time=datetime.utcnow(),
            status="Running",
            logs=""
        )
        self.session.add(run)
        self.session.commit()
        
        run.append_log(f"Started pipeline '{pipeline.name}' (Type: {pipeline.pipeline_type})")
        
        try:
            # 1. INGESTION STAGE
            run.append_log("Stage 1: Executing Ingestion...")
            if file_path:
                if pipeline.pipeline_type.upper() == "JSON":
                    raw_records = Ingestor.ingest_json(file_path)
                else:
                    raw_records = Ingestor.ingest_csv(file_path)
            elif raw_content:
                raw_records = Ingestor.ingest_raw_string(raw_content, content_type)
            else:
                raise ValueError("No input data provided (either file_path or raw_content must be specified).")
                
            total_ingested = len(raw_records)
            run.append_log(f"Ingested {total_ingested} raw records.")
            
            if total_ingested == 0:
                run.complete_run(0, 0, 0)
                run.append_log("Ingestion empty. Terminating pipeline run.")
                return run
                
            # Determine unique keys for duplication check based on pipeline name/type
            p_name = pipeline.name.lower()
            if "allerg" in p_name or "hypersensitivity" in p_name:
                unique_keys = ["patient_code", "substance"]
                cols_expected = 4
                load_type = "Allergy"
            elif "patient" in p_name:
                unique_keys = ["first_name", "last_name", "dob", "phone"]
                cols_expected = 6
                load_type = "Patient"
            elif "appt" in p_name or "appointment" in p_name:
                unique_keys = ["patient_code", "doctor_license", "appointment_date", "time_slot"]
                cols_expected = 5
                load_type = "Appointment"
            elif "vital" in p_name:
                unique_keys = ["patient_code", "measurement_type", "recorded_date"]
                cols_expected = 5
                load_type = "Vital"
            elif "health" in p_name or "visit" in p_name:
                unique_keys = ["patient_code", "doctor_license", "visit_date"]
                cols_expected = 6
                load_type = "HealthRecord"
            elif "prescription" in p_name or "rx" in p_name:
                unique_keys = ["patient_code", "doctor_license", "date_prescribed", "medicine_code"]
                cols_expected = 7
                load_type = "Prescription"
            elif "lab" in p_name or "result" in p_name:
                unique_keys = ["lab_order_id", "parameter_name"]
                cols_expected = 4
                load_type = "LabResult"
            elif "shift" in p_name or "schedule" in p_name:
                unique_keys = ["doctor_license", "weekday", "start_time"]
                cols_expected = 4
                load_type = "DoctorShift"
            else:
                unique_keys = list(raw_records[0].keys())
                cols_expected = len(unique_keys)
                load_type = "Generic"
                
            # 2. CLEANING STAGE (Deduplication)
            run.append_log("Stage 2: Executing Deduplication...")
            deduplicated_records = self.cleaner.remove_duplicates(raw_records, unique_keys)
            duplicate_count = total_ingested - len(deduplicated_records)
            run.append_log(f"Removed {duplicate_count} duplicate records.")
            
            accepted_count = 0
            rejected_count = 0
            validation_reports = []
            
            run.append_log("Stage 3: Running validations and DB landing...")
            # Process row-by-row
            for idx, row in enumerate(deduplicated_records):
                try:
                    # Clean the row attributes first
                    if load_type == "Patient":
                        cleaned = self.cleaner.clean_patient(row)
                        is_valid, errs = self.validator.validate_patient(cleaned)
                    elif load_type == "Appointment":
                        cleaned = self.cleaner.clean_appointment(row)
                        is_valid, errs = self.validator.validate_appointment(cleaned)
                    elif load_type == "Vital":
                        cleaned = self.cleaner.clean_vital(row)
                        is_valid, errs = self.validator.validate_vital(cleaned)
                    elif load_type == "HealthRecord":
                        cleaned = self.cleaner.clean_health_record(row)
                        is_valid, errs = self.validator.validate_health_record(cleaned)
                    elif load_type == "Prescription":
                        cleaned = self.cleaner.clean_prescription(row)
                        is_valid, errs = self.validator.validate_prescription(cleaned)
                    elif load_type == "LabResult":
                        cleaned = self.cleaner.clean_lab_result(row)
                        is_valid, errs = self.validator.validate_lab_result(cleaned)
                    elif load_type == "Allergy":
                        cleaned = self.cleaner.clean_allergy(row)
                        is_valid, errs = self.validator.validate_allergy(cleaned)
                    elif load_type == "DoctorShift":
                        cleaned = self.cleaner.clean_doctor_shift(row)
                        is_valid, errs = self.validator.validate_doctor_shift(cleaned)
                    else:
                        cleaned = row.copy()
                        is_valid, errs = True, []
                        
                    validation_reports.append(errs)
                    
                    if not is_valid:
                        # Log to database PipelineErrors
                        rejected_count += 1
                        err_msg = "; ".join(errs)
                        p_err = PipelineError(
                            run_id=run.id,
                            record_index=idx,
                            raw_data_dict=row,
                            error_message=err_msg,
                            step="Validation"
                        )
                        self.session.add(p_err)
                        continue
                        
                    # 4. TRANSFORMATION STAGE
                    if load_type == "Patient":
                        trans = self.transformer.transform_patient(cleaned)
                        
                        # Database Landing
                        # Generate code if missing
                        from app.services.patient_service import PatientService
                        pat_service = PatientService()
                        p_code = pat_service.generate_next_patient_code()
                        
                        # Insert
                        entity = Patient(
                            first_name=trans["first_name"],
                            last_name=trans["last_name"],
                            dob=trans["dob"],
                            gender=trans["gender"],
                            phone=trans["phone"],
                            email=trans.get("email"),
                            address=trans.get("address"),
                            emergency_name=trans.get("emergency_name"),
                            emergency_phone=trans.get("emergency_phone"),
                            emergency_rel=trans.get("emergency_rel"),
                            blood_group=trans.get("blood_group")
                        )
                        entity.patient_code = p_code
                        self.session.add(entity)
                        
                    elif load_type == "Appointment":
                        trans = self.transformer.transform_appointment(cleaned)
                        entity = Appointment(
                            patient_id=trans["patient_id"],
                            doctor_id=trans["doctor_id"],
                            department_id=trans["department_id"],
                            appointment_date=trans["appointment_date"],
                            time_slot=trans["time_slot"],
                            reason=trans["reason"],
                            status=trans.get("status", "Scheduled"),
                            notes=trans.get("notes")
                        )
                        self.session.add(entity)
                        
                    elif load_type == "Vital":
                        trans = self.transformer.transform_vital(cleaned)
                        entity = VitalRecord(
                            patient_id=trans["patient_id"],
                            measurement_type=trans["measurement_type"],
                            value=trans["value"],
                            unit=trans["unit"],
                            recorded_date=trans["recorded_date"],
                            recorded_by_id=recorded_by_id or 1,
                            notes=trans.get("notes")
                        )
                        self.session.add(entity)
                        
                    elif load_type == "HealthRecord":
                        trans = self.transformer.transform_health_record(cleaned)
                        entity = HealthRecord(
                            patient_id=trans["patient_id"],
                            doctor_id=trans["doctor_id"],
                            appointment_id=None,
                            visit_date=trans["visit_date"],
                            symptoms=trans["symptoms"],
                            observations=trans["observations"],
                            treatment_notes=trans["treatment_notes"],
                            recorded_by_id=recorded_by_id or 1,
                            follow_up_date=parse_date(trans.get("follow_up_date")) if trans.get("follow_up_date") else None
                        )
                        self.session.add(entity)
                        
                    elif load_type == "Prescription":
                        trans = self.transformer.transform_prescription(cleaned)
                        
                        # See if prescription header exists for same doctor, patient, and date
                        rx = self.session.query(Prescription).filter_by(
                            patient_id=trans["patient_id"],
                            doctor_id=trans["doctor_id"],
                            date_prescribed=trans["date_prescribed"]
                        ).first()
                        
                        if not rx:
                            rx = Prescription(
                                patient_id=trans["patient_id"],
                                doctor_id=trans["doctor_id"],
                                date_prescribed=trans["date_prescribed"],
                                notes="Created via Pipeline Bulk Load"
                            )
                            self.session.add(rx)
                            self.session.flush() # Flush to populate ID
                            
                        # Add item
                        entity = PrescriptionItem(
                            prescription_id=rx.id,
                            medicine_id=trans["medicine_id"],
                            dosage=trans["dosage"],
                            frequency=trans["frequency"],
                            duration=trans["duration"],
                            instructions=trans.get("instructions")
                        )
                        self.session.add(entity)
                        
                    elif load_type == "LabResult":
                        trans = self.transformer.transform_lab_result(cleaned)
                        ref_ranges = {
                            "hba1c": (4.0, 5.6),
                            "hemoglobin": (12.0, 17.5),
                            "cholesterol": (0.0, 200.0),
                            "glucose": (70.0, 99.0),
                            "potassium": (3.5, 5.1),
                            "sodium": (135.0, 145.0),
                            "wbc": (4.0, 11.0),
                            "creatinine": (0.6, 1.2)
                        }
                        key = trans["parameter_name"].lower().strip()
                        ref_str = "Not Checked"
                        is_abnormal = False
                        for k, (low, high) in ref_ranges.items():
                            if k in key:
                                ref_str = f"{low} - {high}"
                                if trans["value"] < low or trans["value"] > high:
                                    is_abnormal = True
                                break
                        entity = LabResult(
                            lab_order_id=trans["lab_order_id"],
                            parameter_name=trans["parameter_name"],
                            value=trans["value"],
                            unit=trans["unit"],
                            reference_range=ref_str,
                            is_abnormal=is_abnormal,
                            remarks=trans.get("remarks")
                        )
                        self.session.add(entity)
                        
                        # Set associated lab order to Completed
                        order = self.session.query(LabOrder).filter_by(id=trans["lab_order_id"]).first()
                        if order:
                            order.status = "Completed"
                            
                    elif load_type == "Allergy":
                        trans = self.transformer.transform_allergy(cleaned)
                        entity = Allergy(
                            patient_id=trans["patient_id"],
                            allergy_type=trans["allergy_type"],
                            substance=trans["substance"],
                            severity=trans["severity"],
                            reaction_details=trans.get("reaction_details"),
                            status="Active"
                        )
                        self.session.add(entity)
                        
                    elif load_type == "DoctorShift":
                        trans = self.transformer.transform_doctor_shift(cleaned)
                        entity = DoctorShift(
                            doctor_id=trans["doctor_id"],
                            weekday=trans["weekday"],
                            start_time=trans["start_time"],
                            end_time=trans["end_time"],
                            status="Active"
                        )
                        self.session.add(entity)
                        
                    accepted_count += 1
                    
                except Exception as row_ex:
                    self.session.rollback()
                    rejected_count += 1
                    p_err = PipelineError(
                        run_id=run.id,
                        record_index=idx,
                        raw_data_dict=row,
                        error_message=f"System Error: {str(row_ex)}",
                        step="Landing"
                    )
                    self.session.add(p_err)
                    
            # 5. DATA QUALITY AUDIT STAGE
            run.append_log("Stage 4: Running Data Quality Audit...")
            dq_metrics = DataQualityAuditor.audit_records(
                raw_records=raw_records,
                validation_reports=validation_reports,
                duplicate_count=duplicate_count,
                total_columns_expected=cols_expected
            )
            
            run.append_log(f"Data Quality Score computed: {dq_metrics.get('quality_score', 0)}/100")
            
            # Commit successfully processed rows to DB
            self.session.commit()
            
            # 6. AGGREGATION & SUMMARY STAGE
            run.append_log("Stage 5: Computing Aggregations...")
            agg = Aggregator(self.session)
            # Store general stats
            run.complete_run(accepted_count, rejected_count, rejected_count)
            run.append_log(f"Pipeline execution completed. Accepted: {accepted_count}, Rejected: {rejected_count}")
            
            # Write Audit log
            log = AuditLog(
                user_id=recorded_by_id,
                action="IMPORT",
                module="Pipelines",
                record_id=pipeline.id,
                description=f"Executed pipeline run {run.id} for {pipeline.name}. Processed: {total_ingested}, Accepted: {accepted_count}, Score: {dq_metrics.get('quality_score')}",
                ip_address=None,
                user_agent=None
            )
            self.session.add(log)
            self.session.commit()
            
            return run
            
        except Exception as e:
            self.session.rollback()
            run.fail_run(str(e))
            tb = traceback.format_exc()
            run.append_log(f"Traceback:\n{tb}")
            self.session.commit()
            logger.error(f"Pipeline execution crashed: {e}")
            return run
