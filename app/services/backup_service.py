import os
import json
from datetime import datetime
from app.services.base import BaseService
from app.models import (
    Department, User, Patient, Doctor, Appointment, HealthRecord, VitalRecord,
    MedicalHistory, Medicine, Prescription, PrescriptionItem, Pipeline,
    PipelineRun, PipelineError, Notification, Reminder, AuditLog, ICD10Code,
    DrugInteraction, Allergy, Immunization, LabOrder, LabResult, DoctorShift,
    DoctorLeave, QueueEntry, InsurancePolicy, InsuranceClaim, Message
)
from flask import current_app
from sqlalchemy import MetaData

class BackupService(BaseService):
    """BackupService handling full DB state serialization to JSON and data restorations."""
    
    def __init__(self):
        super().__init__()
        # Explicit tables list ordered by foreign key dependency hierarchy
        self.tables_hierarchy = [
            (Department, "departments"),
            (User, "users"),
            (Message, "internal_messages"),
            (Patient, "patients"),
            (Allergy, "allergies"),
            (Immunization, "immunizations"),
            (InsurancePolicy, "insurance_policies"),
            (Doctor, "doctors"),
            (DoctorShift, "doctor_shifts"),
            (DoctorLeave, "doctor_leaves"),
            (Appointment, "appointments"),
            (QueueEntry, "clinic_queue"),
            (InsuranceClaim, "insurance_claims"),
            (LabOrder, "lab_orders"),
            (LabResult, "lab_results"),
            (HealthRecord, "health_records"),
            (VitalRecord, "vital_records"),
            (MedicalHistory, "medical_histories"),
            (Medicine, "medicines"),
            (DrugInteraction, "drug_interactions"),
            (Prescription, "prescriptions"),
            (PrescriptionItem, "prescription_items"),
            (Pipeline, "pipelines"),
            (PipelineRun, "pipeline_runs"),
            (PipelineError, "pipeline_errors"),
            (Notification, "notifications"),
            (Reminder, "reminders"),
            (AuditLog, "audit_logs"),
            (ICD10Code, "icd10_codes")
        ]

    def create_backup(self, user_id=None):
        """Dumps the database tables into a structured JSON file."""
        backup_dir = current_app.config["BACKUP_DIR"]
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"backup_{timestamp}.json"
        filepath = os.path.join(backup_dir, filename)
        
        backup_data = {
            "metadata": {
                "created_at": datetime.utcnow().isoformat(),
                "created_by": user_id,
                "version": "1.0",
                "tables": []
            },
            "data": {}
        }
        
        try:
            for model_cls, tablename in self.tables_hierarchy:
                records = self.session.query(model_cls).all()
                rows = [r.to_dict() for r in records]
                backup_data["data"][tablename] = rows
                backup_data["metadata"]["tables"].append({
                    "name": tablename,
                    "record_count": len(rows)
                })
                
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(backup_data, f, default=str, indent=2)
                
            # Log action in audit log
            log = AuditLog(
                user_id=user_id,
                action="BACKUP",
                module="Backup",
                description=f"Database backup created: {filename}. Total tables: {len(self.tables_hierarchy)}."
            )
            self.add(log)
            self.commit()
            
            return filename, None
            
        except Exception as e:
            self.logger.error(f"Failed to create database backup: {e}")
            return None, f"Backup creation failed: {str(e)}"

    def list_backups(self):
        """Lists files in the backup directory with metadata summaries."""
        backup_dir = current_app.config["BACKUP_DIR"]
        if not os.path.exists(backup_dir):
            return []
            
        backups = []
        for f in os.listdir(backup_dir):
            if f.endswith(".json") and f.startswith("backup_"):
                path = os.path.join(backup_dir, f)
                size_bytes = os.path.getsize(path)
                mtime = datetime.fromtimestamp(os.path.getmtime(path))
                
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        # Only parse metadata header to be fast
                        raw_meta = fh.read(1024)
                        # Find end of metadata block
                        end_meta = raw_meta.find('"data":')
                        if end_meta != -1:
                            meta_str = raw_meta[:end_meta].strip()
                            if meta_str.endswith(","):
                                meta_str = meta_str[:-1]
                            meta_str += "}" # close JSON block
                            meta = json.loads(meta_str).get("metadata", {})
                        else:
                            meta = {}
                except Exception:
                    meta = {}
                    
                backups.append({
                    "filename": f,
                    "size_kb": round(size_bytes / 1024, 2),
                    "created_at": meta.get("created_at", mtime.isoformat()),
                    "record_count": sum(t.get("record_count", 0) for t in meta.get("tables", []))
                })
                
        # Sort backups: newest first
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups

    def delete_backup(self, filename):
        """Deletes a backup file."""
        backup_dir = current_app.config["BACKUP_DIR"]
        path = os.path.join(backup_dir, filename)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    def restore_backup(self, filename, user_id=None):
        """Restores the database state from a backup file."""
        backup_dir = current_app.config["BACKUP_DIR"]
        filepath = os.path.join(backup_dir, filename)
        
        if not os.path.exists(filepath):
            return False, f"Backup file '{filename}' not found."
            
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                backup_data = json.load(f)
                
            if "metadata" not in backup_data or "data" not in backup_data:
                return False, "Invalid backup format: missing metadata or data structure."
                
            # WIPE CURRENT DATABASE TABLES IN REVERSE HIERARCHY
            for model_cls, tablename in reversed(self.tables_hierarchy):
                self.session.query(model_cls).delete()
            self.session.commit()
            
            # LOAD DATA IN ORDER OF HIERARCHY
            for model_cls, tablename in self.tables_hierarchy:
                rows = backup_data["data"].get(tablename, [])
                for row in rows:
                    # Inspect signature of model_cls __init__ and pass dummy defaults
                    import inspect
                    from datetime import date
                    
                    sig = inspect.signature(model_cls.__init__)
                    dummy_args = {}
                    for param in sig.parameters.values():
                        if param.name in ['self', 'args', 'kwargs']:
                            continue
                        if param.default == inspect.Parameter.empty:
                            col = model_cls.__table__.columns.get(param.name)
                            if col is not None:
                                col_type = str(col.type).upper()
                                if "DATE" in col_type or "TIME" in col_type:
                                    dummy_args[param.name] = date.today()
                                elif "INT" in col_type or "NUM" in col_type or "FLOAT" in col_type:
                                    dummy_args[param.name] = 0
                                elif "BOOL" in col_type:
                                    dummy_args[param.name] = False
                                else:
                                    dummy_args[param.name] = ""
                            else:
                                if "date" in param.name or "dob" in param.name:
                                    dummy_args[param.name] = date.today()
                                elif "id" in param.name or "index" in param.name:
                                    dummy_args[param.name] = 0
                                elif "raw_data" in param.name or "config" in param.name:
                                    dummy_args[param.name] = {}
                                else:
                                    dummy_args[param.name] = ""
                    
                    entity = model_cls(**dummy_args)
                    for col in model_cls.__table__.columns:
                        val = row.get(col.name)
                        if val is not None:
                            # If column type is DateTime/Date, parse it
                            if str(col.type).startswith("DATETIME") or str(col.type).startswith("TIMESTAMP"):
                                # If it's a string, parse it
                                if isinstance(val, str):
                                    # Handle isoformat datetime
                                    val = val.replace("Z", "")
                                    try:
                                        val = datetime.fromisoformat(val)
                                    except ValueError:
                                        val = datetime.strptime(val, "%Y-%m-%d %H:%M:%S")
                            elif str(col.type).startswith("DATE"):
                                if isinstance(val, str):
                                    val = datetime.fromisoformat(val).date()
                            setattr(entity, col.name, val)
                            
                    self.session.add(entity)
                self.session.flush() # Flush each table set to verify constraints
                
            self.session.commit()
            
            # Log action
            log = AuditLog(
                user_id=user_id,
                action="RESTORE",
                module="Backup",
                description=f"Database restored from backup file: {filename}."
            )
            self.add(log)
            self.commit()
            
            return True, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Failed to restore database from backup '{filename}': {e}")
            import traceback
            traceback.print_exc()
            return False, f"Restore failed: {str(e)}"
