from datetime import datetime
from app.services.base import BaseService
from app.models.pipeline import Pipeline, PipelineRun, PipelineError
from app.pipelines.engine import PipelineEngine
from app.models.audit import AuditLog
import logging

class PipelineService(BaseService):
    """PipelineService managing pipeline metadata and run history logs."""
    
    def __init__(self):
        super().__init__()
        self.engine = PipelineEngine()

    def create_pipeline(self, name, description=None, pipeline_type="CSV", config=None, 
                        user_id=None, ip_address=None, user_agent=None):
        """Creates a pipeline definition row in the database."""
        existing = self.session.query(Pipeline).filter_by(name=name).first()
        if existing:
            return None, f"Pipeline name '{name}' is already defined."
            
        try:
            pipeline = Pipeline(
                name=name,
                description=description,
                pipeline_type=pipeline_type,
                config=config
            )
            self.add(pipeline)
            self.commit()
            
            # Log action
            log = AuditLog(
                user_id=user_id,
                action="CREATE",
                module="Pipelines",
                record_id=pipeline.id,
                description=f"Created pipeline definition: {pipeline.name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return pipeline, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating pipeline: {e}")
            return None, "Failed to create pipeline configuration."

    def run_pipeline(self, pipeline_id, file_path=None, raw_content=None, content_type="csv", user_id=None):
        """Executes a pipeline batch run using the PipelineEngine."""
        # The engine manages its own transactions and audits internally
        return self.engine.run_pipeline(
            pipeline_id=pipeline_id,
            file_path=file_path,
            raw_content=raw_content,
            content_type=content_type,
            recorded_by_id=user_id
        )

    def get_pipeline_runs_paginated(self, pipeline_id=None, status=None, page=1, per_page=20):
        """Fetches a paginated history of pipeline runs."""
        q = self.session.query(PipelineRun).join(Pipeline)
        
        if pipeline_id:
            q = q.filter(PipelineRun.pipeline_id == int(pipeline_id))
            
        if status:
            q = q.filter(PipelineRun.status == status)
            
        return q.order_by(PipelineRun.start_time.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

    def get_pipeline_run_details(self, run_id):
        """Fetches run execution details and errors."""
        run = self.session.get(PipelineRun, run_id)
        if not run:
            return None
        errors = self.session.query(PipelineError).filter_by(run_id=run_id).order_by(PipelineError.record_index.asc()).all()
        return {
            "run": run,
            "errors": errors
        }

    def delete_pipeline(self, pipeline_id, user_id=None, ip_address=None, user_agent=None):
        """Deletes a pipeline definition and all its run histories."""
        pipeline = self.session.get(Pipeline, pipeline_id)
        if not pipeline:
            return False, "Pipeline not found."
            
        try:
            name = pipeline.name
            self.delete(pipeline)
            
            log = AuditLog(
                user_id=user_id,
                action="DELETE",
                module="Pipelines",
                record_id=pipeline_id,
                description=f"Deleted pipeline definition: {name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error deleting pipeline {pipeline_id}: {e}")
            return False, "Failed to delete pipeline."
