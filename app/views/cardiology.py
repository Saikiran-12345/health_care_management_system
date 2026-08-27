from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.cardiology_service import CardiologyService
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required

cardiology_bp = Blueprint("cardiology", __name__, url_prefix="/cardiology")

@cardiology_bp.route("")
@login_required
@role_required(["Administrator", "Doctor"])
def index():
    """Displays cardiovascular surveillance registries overview."""
    service = CardiologyService()
    patients = service.get_cardiology_patients()
    aggregates = service.audit_cardiology_registry(user_id=session.get("user_id"))

    return render_template(
        "cardiology/index.html",
        patients=patients,
        stats=aggregates
    )

@cardiology_bp.route("/patient/<int:patient_id>/assess", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def assess(patient_id):
    """Calculates cardiology risk scores indicators for a patient."""
    service = CardiologyService()
    pat_service = PatientService()
    
    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("cardiology.index"))

    assessment, err = service.calculate_cardiovascular_risk(patient_id)
    if err:
        flash(err, "danger")
        return redirect(url_for("cardiology.index"))

    return render_template(
        "cardiology/assess.html",
        patient=patient,
        assessment=assessment
    )
