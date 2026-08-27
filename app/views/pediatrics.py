from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.pediatrics_service import PediatricsService
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required

pediatrics_bp = Blueprint("pediatrics", __name__, url_prefix="/pediatrics")

@pediatrics_bp.route("")
@login_required
@role_required(["Administrator", "Doctor"])
def index():
    """Displays pediatric growth and development registries console."""
    service = PediatricsService()
    patients = service.get_pediatric_patients()
    stats = service.calculate_pediatric_registry_stats()

    return render_template(
        "pediatrics/index.html",
        patients=patients,
        stats=stats
    )

@pediatrics_bp.route("/patient/<int:patient_id>/assess", methods=["GET"])
@login_required
@role_required(["Administrator", "Doctor"])
def assess(patient_id):
    """Calculates milestone percentiles and provides directives."""
    service = PediatricsService()
    pat_service = PatientService()

    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("pediatrics.index"))

    assessment, err = service.calculate_growth_percentile(patient_id)
    if err:
        flash(err, "danger")
        return redirect(url_for("pediatrics.index"))

    return render_template(
        "pediatrics/assess.html",
        patient=patient,
        assessment=assessment
    )
