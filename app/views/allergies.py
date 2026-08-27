from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.allergy_service import AllergyService
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required

allergies_bp = Blueprint("allergies", __name__, url_prefix="/allergies")

@allergies_bp.route("/patient/<int:patient_id>/create", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor", "Receptionist"])
def create(patient_id):
    """Logs a new patient clinical allergy."""
    pat_service = PatientService()
    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("patients.index"))

    if request.method == "POST":
        allergy_type = request.form.get("allergy_type")
        substance = request.form.get("substance")
        severity = request.form.get("severity")
        reaction_details = request.form.get("reaction_details")
        
        service = AllergyService()
        allergy, err = service.create_allergy(
            patient_id=patient_id,
            allergy_type=allergy_type,
            substance=substance,
            severity=severity,
            reaction_details=reaction_details,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Allergy to '{substance}' logged successfully for {patient.full_name}.", "success")
            return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("allergies/form.html", patient=patient)

@allergies_bp.route("/<int:allergy_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def edit(allergy_id):
    """Edits severity or notes on an allergy record."""
    service = AllergyService()
    allergy = service.get_allergy_by_id(allergy_id)
    if not allergy:
        flash("Allergy record not found.", "danger")
        return redirect(url_for("patients.index"))

    if request.method == "POST":
        severity = request.form.get("severity")
        reaction_details = request.form.get("reaction_details")
        status = request.form.get("status", "Active")
        
        updated, err = service.update_allergy(
            allergy_id=allergy_id,
            severity=severity,
            reaction_details=reaction_details,
            status=status,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash("Allergy record updated successfully.", "success")
            return redirect(url_for("patients.detail", patient_id=allergy.patient_id))

    return render_template("allergies/form.html", allergy=allergy, patient=allergy.patient)

@allergies_bp.route("/<int:allergy_id>/resolve", methods=["POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def resolve(allergy_id):
    """Quickly resolves/deactivates an allergy record."""
    service = AllergyService()
    allergy = service.get_allergy_by_id(allergy_id)
    if not allergy:
        flash("Allergy record not found.", "danger")
        return redirect(url_for("patients.index"))
        
    allergy.deactivate()
    flash(f"Allergy to '{allergy.substance}' marked resolved.", "success")
    return redirect(url_for("patients.detail", patient_id=allergy.patient_id))
