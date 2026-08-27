from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.audit_service import AuditService
from app.models.audit import AuditLog
from app.utils.decorators import login_required, role_required
from app import db

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")
audit_service = AuditService()

@audit_bp.route("/", methods=["GET"])
@login_required
@role_required("Administrator")
def index():
    """Lists security audit logs with action filters and paginated search."""
    query = request.args.get("query", "")
    action = request.args.get("action", "")
    module = request.args.get("module", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    pagination = audit_service.search_audit_logs_paginated(
        query=query,
        action=action or None,
        module=module or None,
        date_from=date_from or None,
        date_to=date_to or None,
        page=page,
        per_page=per_page
    )
    
    # Load distinct actions/modules for filters dropdown
    actions_query = db.session.execute(db.select(AuditLog.action).distinct()).all() if False else ["LOGIN_SUCCESS", "LOGIN_FAILED", "CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT", "BACKUP", "RESTORE"]
    modules_query = ["Auth", "Patients", "Doctors", "Appointments", "HealthRecords", "Vitals", "Medicines", "Prescriptions", "Pipelines", "Backup", "Settings"]
    
    return render_template(
        "audit/index.html",
        pagination=pagination,
        actions=actions_query,
        modules=modules_query,
        query=query,
        action=action,
        module=module,
        date_from=date_from,
        date_to=date_to
    )


@audit_bp.route("/prune", methods=["POST"])
@login_required
@role_required("Administrator")
def prune():
    """Prunes audit logs older than the configured threshold (default 90 days)."""
    retention_days = 90
    user_settings = session.get("user_settings")
    if user_settings and "backup_retention_days" in user_settings:
        try:
            retention_days = int(user_settings["backup_retention_days"])
        except ValueError:
            pass
            
    pruned = audit_service.prune_logs(retention_days)
    flash(f"Audit log cleanup completed. Pruned {pruned} older records.", "success")
    return redirect(url_for("audit.index"))
