from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from app.services.pipeline_service import PipelineService
from app.services.import_service import ImportService
from app.models.pipeline import Pipeline, PipelineRun
from app.utils.decorators import login_required, role_required
import os

pipelines_bp = Blueprint("pipelines", __name__, url_prefix="/pipelines")
pipeline_service = PipelineService()
import_service = ImportService()

@pipelines_bp.route("/", methods=["GET"])
@login_required
@role_required("Administrator")
def index():
    """Lists pipeline configurations, auto-provisioning defaults if empty."""
    # Seed default pipelines if not present
    import_service.provision_default_pipelines()
    
    pipelines = pipeline_service.session.query(Pipeline).order_by(Pipeline.name.asc()).all()
    return render_template("pipelines/index.html", pipelines=pipelines)


@pipelines_bp.route("/runs", methods=["GET"])
@login_required
@role_required("Administrator")
def runs_list():
    """Lists history of pipeline execution runs with pagination."""
    status = request.args.get("status", "")
    pipeline_id = request.args.get("pipeline_id", "")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    pagination = pipeline_service.get_pipeline_runs_paginated(
        pipeline_id=pipeline_id or None,
        status=status or None,
        page=page,
        per_page=per_page
    )
    
    pipelines = pipeline_service.session.query(Pipeline).all()
    
    return render_template(
        "pipelines/runs.html",
        pagination=pagination,
        pipelines=pipelines,
        status=status,
        pipeline_id=pipeline_id
    )


@pipelines_bp.route("/<int:pipeline_id>/run", methods=["GET", "POST"])
@login_required
@role_required("Administrator")
def run_pipeline(pipeline_id):
    """Triggers an interactive manual file upload or string area pipeline execution."""
    pipeline = pipeline_service.session.get(Pipeline, pipeline_id)
    if not pipeline:
        flash("Pipeline configuration not found.", "error")
        return redirect(url_for("pipelines.index"))
        
    if request.method == "POST":
        # Handle file upload vs textarea content
        raw_content = request.form.get("raw_content")
        uploaded_file = request.files.get("upload_file")
        content_type = request.form.get("content_type", "csv")
        
        file_path = None
        
        # Save file to uploads folder if present
        if uploaded_file and uploaded_file.filename != "":
            upload_dir = current_app.config["UPLOAD_DIR"]
            os.makedirs(upload_dir, exist_ok=True)
            filename = f"upload_{pipeline_id}_{int(os.times()[4])}_{uploaded_file.filename}"
            file_path = os.path.join(upload_dir, filename)
            uploaded_file.save(file_path)
            
        try:
            user_id = session.get("user_id")
            
            # Execute run
            if file_path:
                run = pipeline_service.run_pipeline(
                    pipeline_id=pipeline_id,
                    file_path=file_path,
                    user_id=user_id
                )
            else:
                run = pipeline_service.run_pipeline(
                    pipeline_id=pipeline_id,
                    raw_content=raw_content,
                    content_type=content_type,
                    user_id=user_id
                )
                
            flash(f"Pipeline executed. Status: {run.status}. Accepted: {run.records_accepted}, Errors: {run.error_count}", "success")
            return redirect(url_for("pipelines.run_details", run_id=run.id))
            
        except Exception as e:
            flash(f"Execution failed: {str(e)}", "error")
            return render_template("pipelines/run_form.html", pipeline=pipeline)
            
    return render_template("pipelines/run_form.html", pipeline=pipeline)


@pipelines_bp.route("/runs/<int:run_id>", methods=["GET"])
@login_required
@role_required("Administrator")
def run_details(run_id):
    """Displays detailed pipeline run logs and row-level rejection details."""
    details = pipeline_service.get_pipeline_run_details(run_id)
    if not details:
        flash("Pipeline run not found.", "error")
        return redirect(url_for("pipelines.runs_list"))
        
    return render_template(
        "pipelines/run_details.html",
        run=details["run"],
        errors=details["errors"]
    )
