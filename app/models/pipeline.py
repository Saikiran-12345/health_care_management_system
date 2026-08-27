from app import db
from app.models.base import BaseModel
from sqlalchemy.orm import relationship
import json

class Pipeline(BaseModel):
    """Pipeline Model representing data pipelines configured in CareFlow."""
    __tablename__ = "pipelines"
    
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    # Types: CSV, JSON, DB_Sync
    pipeline_type = db.Column(db.String(50), nullable=False, default="CSV")
    status = db.Column(db.String(20), nullable=False, default="Active")
    
    # Store settings like mappings, schema definitions, defaults
    config_json = db.Column(db.Text, nullable=True)
    
    # Relationships
    runs = relationship("PipelineRun", back_populates="pipeline", cascade="all, delete-orphan")

    def __init__(self, name, description=None, pipeline_type="CSV", status="Active", config=None):
        self.name = name.strip()
        self.description = description
        self.pipeline_type = pipeline_type
        self.status = status
        if config:
            self.set_config(config)
        else:
            self.config_json = json.dumps({})

    def get_config(self):
        """Loads and returns configuration dictionary."""
        if not self.config_json:
            return {}
        try:
            return json.loads(self.config_json)
        except Exception:
            return {}

    def set_config(self, config_dict):
        """Dumps config to JSON string."""
        self.config_json = json.dumps(config_dict)

    def __repr__(self):
        return f"<Pipeline {self.name} - {self.pipeline_type}>"


class PipelineRun(BaseModel):
    """PipelineRun Model tracking execution instances of pipelines."""
    __tablename__ = "pipeline_runs"
    
    pipeline_id = db.Column(db.Integer, db.ForeignKey("pipelines.id", ondelete="CASCADE"), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=True)
    
    # Statuses: Pending, Running, Completed, Failed, Cancelled
    status = db.Column(db.String(20), nullable=False, default="Pending", index=True)
    
    records_processed = db.Column(db.Integer, nullable=False, default=0)
    records_accepted = db.Column(db.Integer, nullable=False, default=0)
    records_rejected = db.Column(db.Integer, nullable=False, default=0)
    error_count = db.Column(db.Integer, nullable=False, default=0)
    
    logs = db.Column(db.Text, nullable=True)
    
    # Relationships
    pipeline = relationship("Pipeline", back_populates="runs")
    errors = relationship("PipelineError", back_populates="run", cascade="all, delete-orphan")

    def __init__(self, pipeline_id, start_time, status="Pending", records_processed=0,
                 records_accepted=0, records_rejected=0, error_count=0, logs=None):
        self.pipeline_id = pipeline_id
        self.start_time = start_time
        self.status = status
        self.records_processed = records_processed
        self.records_accepted = records_accepted
        self.records_rejected = records_rejected
        self.error_count = error_count
        self.logs = logs or ""

    def append_log(self, message):
        """Appends a new line of text to the execution log."""
        from datetime import datetime
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        self.logs = f"{self.logs or ''}[{timestamp}] {message}\n"
        self.save()

    def complete_run(self, accepted, rejected, errs=0):
        """Completes the pipeline run and sets details."""
        from datetime import datetime
        self.status = "Completed"
        self.end_time = datetime.utcnow()
        self.records_accepted = accepted
        self.records_rejected = rejected
        self.error_count = errs
        self.records_processed = accepted + rejected
        self.save()

    def fail_run(self, error_msg):
        """Marks the run as failed."""
        from datetime import datetime
        self.status = "Failed"
        self.end_time = datetime.utcnow()
        self.append_log(f"Pipeline failed: {error_msg}")
        self.save()

    def __repr__(self):
        return f"<PipelineRun {self.id} Pipeline:{self.pipeline_id} Status:{self.status}>"


class PipelineError(BaseModel):
    """PipelineError Model logging records that failed processing."""
    __tablename__ = "pipeline_errors"
    
    run_id = db.Column(db.Integer, db.ForeignKey("pipeline_runs.id", ondelete="CASCADE"), nullable=False)
    record_index = db.Column(db.Integer, nullable=False)
    raw_data = db.Column(db.Text, nullable=False)  # JSON representation of raw input row
    error_message = db.Column(db.Text, nullable=False)
    
    # Step where error happened: Ingestion, Validation, Cleaning, Transformation, Aggregation, Database
    step = db.Column(db.String(50), nullable=False)
    
    # Inverse relationship
    run = relationship("PipelineRun", back_populates="errors")

    def __init__(self, run_id, record_index, raw_data_dict, error_message, step):
        self.run_id = run_id
        self.record_index = record_index
        self.raw_data = json.dumps(raw_data_dict)
        self.error_message = error_message
        self.step = step

    def get_raw_data(self):
        """Deserializes the logged raw record."""
        try:
            return json.loads(self.raw_data)
        except Exception:
            return {}

    def __repr__(self):
        return f"<PipelineError Run:{self.run_id} Index:{self.record_index} Msg:{self.error_message[:30]}>"
