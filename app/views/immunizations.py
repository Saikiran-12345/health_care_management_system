from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.immunization_service import ImmunizationService
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required

immunizations_bp = Blueprint("immunizations", __name__, url_prefix="/immunizations")

@immunizations_bp.route("/patient/<int:patient_id>/create", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor", "Receptionist"])
def create(patient_id):
    """Records a new patient vaccination event."""
    pat_service = PatientService()
    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("patients.index"))

    if request.method == "POST":
        vaccine_name = request.form.get("vaccine_name")
        code = request.form.get("code")
        date_administered = request.form.get("date_administered")
        dosage = request.form.get("dosage")
        batch_number = request.form.get("batch_number")
        notes = request.form.get("notes")
        
        service = ImmunizationService()
        imm, err = service.record_immunization(
            patient_id=patient_id,
            vaccine_name=vaccine_name,
            code=code,
            date_administered=date_administered,
            dosage=dosage,
            batch_number=batch_number,
            notes=notes,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Vaccination record for '{vaccine_name}' logged successfully.", "success")
            return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("immunizations/form.html", patient=patient)

@immunizations_bp.route("/<int:imm_id>/delete", methods=["POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def delete(imm_id):
    """Deletes a vaccination record from history ledger."""
    service = ImmunizationService()
    imm = service.get_immunization_by_id(imm_id)
    if not imm:
        flash("Immunization record not found.", "danger")
        return redirect(url_for("patients.index"))
        
    patient_id = imm.patient_id
    success, err = service.delete_immunization(imm_id, user_id=session.get("user_id"))
    
    if success:
        flash("Vaccination record deleted from ledger.", "success")
    else:
        flash(err, "danger")
        
    return redirect(url_for("patients.detail", patient_id=patient_id))
