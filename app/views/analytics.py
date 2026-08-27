from flask import Blueprint, render_template, jsonify, session, abort
from app.pipelines.aggregation import Aggregator
from app.utils.decorators import login_required, role_required
from app import db

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")

@analytics_bp.route("/", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor")
def index():
    """Renders the main analytics dashboard interface."""
    return render_template("analytics/index.html")


@analytics_bp.route("/data/appointments", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor")
def appointments_data():
    """Returns appointment completion rates and monthly trends data."""
    agg = Aggregator(db.session)
    monthly = agg.aggregate_appointments_by_month()
    rates = agg.aggregate_appointment_completion_rates()
    return jsonify({
        "monthly_trends": monthly,
        "completion_rates": rates
    })


@analytics_bp.route("/data/departments", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor")
def departments_data():
    """Returns patient loads across clinical departments."""
    agg = Aggregator(db.session)
    loads = agg.aggregate_patients_by_department()
    return jsonify(loads)


@analytics_bp.route("/data/vitals", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor")
def vitals_data():
    """Returns statistical vital signs range counts."""
    agg = Aggregator(db.session)
    stats = agg.aggregate_vital_statistics()
    return jsonify(stats)


@analytics_bp.route("/data/pipelines", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor")
def pipelines_data():
    """Returns pipeline run execution statistics."""
    from app.models.pipeline import PipelineRun
    total_runs = db.session.query(PipelineRun).count()
    success_runs = db.session.query(PipelineRun).filter_by(status="Completed").count()
    failed_runs = db.session.query(PipelineRun).filter_by(status="Failed").count()
    cancelled_runs = db.session.query(PipelineRun).filter_by(status="Cancelled").count()
    
    return jsonify({
        "total_runs": total_runs,
        "completed": success_runs,
        "failed": failed_runs,
        "cancelled": cancelled_runs,
        "success_rate": round((success_runs / total_runs * 100), 1) if total_runs > 0 else 100.0
    })
