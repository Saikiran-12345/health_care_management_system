from app.services.base import BaseService
from app.services.pipeline_service import PipelineService
from app.models.pipeline import Pipeline
from app.models.audit import AuditLog

class ImportService(BaseService):
    """ImportService provisioning default pipelines and executing data imports."""
    
    def __init__(self):
        super().__init__()
        self.pipeline_service = PipelineService()

    def provision_default_pipelines(self):
        """Ensures that default pipelines exist in the database."""
        defaults = [
            ("Patient Bulk Import", "Ingests raw patient files into the database.", "CSV"),
            ("Appointment Bulk Import", "Ingests raw appointments referencing patient codes.", "CSV"),
            ("Vitals Bulk Import", "Ingests raw patient vital records.", "CSV"),
            ("HealthRecord Bulk Import", "Ingests raw patient visit consult logs.", "CSV"),
            ("Prescription Bulk Import", "Ingests raw prescription line items.", "CSV")
        ]
        
        pipelines_map = {}
        for name, desc, p_type in defaults:
            pipe = self.session.query(Pipeline).filter_by(name=name).first()
            if not pipe:
                pipe, _ = self.pipeline_service.create_pipeline(
                    name=name,
                    description=desc,
                    pipeline_type=p_type
                )
            pipelines_map[name] = pipe
        return pipelines_map

    def import_raw_data(self, pipeline_name, raw_content, content_type="csv", user_id=None):
        """Looks up or provisions the target pipeline, then executes the pipeline run."""
        self.provision_default_pipelines()
        
        pipeline = self.session.query(Pipeline).filter_by(name=pipeline_name).first()
        if not pipeline:
            return None, f"Pipeline '{pipeline_name}' could not be resolved."
            
        try:
            # Execute run
            run = self.pipeline_service.run_pipeline(
                pipeline_id=pipeline.id,
                raw_content=raw_content,
                content_type=content_type,
                user_id=user_id
            )
            return run, None
        except Exception as e:
            self.logger.error(f"Error running raw import for {pipeline_name}: {e}")
            return None, f"Import process failed: {str(e)}"
