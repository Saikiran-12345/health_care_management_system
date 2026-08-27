from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.endocrinology_service import EndocrinologyService
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required

endocrinology_bp = Blueprint("endocrinology", __name__, url_prefix="/endocrinology")

@endocrinology_bp.route("")
@login_required
@role_required(["Administrator", "Doctor"])
def index():
    """Displays diabetes registries overview console."""
    service = EndocrinologyService()
    patients = service.get_diabetic_patients()
    stats = service.calculate_endocrinology_stats()

    return render_template(
        "endocrinology/index.html",
        patients=patients,
        stats=stats
    )

@endocrinology_bp.route("/patient/<int:patient_id>/evaluate", methods=["GET"])
@login_required
@role_required(["Administrator", "Doctor"])
def evaluate(patient_id):
    """Evaluates glucose control logs and generates alerts."""
    service = EndocrinologyService()
    pat_service = PatientService()

    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("endocrinology.index"))

    evaluation, err = service.evaluate_glycemic_control(patient_id)
    if err:
        flash(err, "danger")
        return redirect(url_for("endocrinology.index"))

    return render_template(
        "endocrinology/evaluate.html",
        patient=patient,
        evaluation=evaluation
    )
