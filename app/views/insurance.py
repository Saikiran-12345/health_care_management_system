from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.insurance_service import InsuranceService
from app.services.patient_service import PatientService
from app.services.appointment_service import AppointmentService
from app.utils.decorators import login_required, role_required

insurance_bp = Blueprint("insurance", __name__, url_prefix="/insurance")

@insurance_bp.route("")
@login_required
@role_required(["Administrator", "Receptionist", "Doctor"])
def index():
    """Insurance Policy and Claims dashboard console."""
    service = InsuranceService()
    query = request.args.get("query", "")
    status = request.args.get("status", "")
    page = request.args.get("page", 1, type=int)

    pagination = service.search_claims_paginated(
        query=query,
        status=status,
        page=page,
        per_page=15
    )
    
    claims_stats = service.calculate_claims_aggregates()

    return render_template(
        "insurance/index.html",
        pagination=pagination,
        stats=claims_stats,
        query=query,
        status=status
    )

@insurance_bp.route("/patient/<int:patient_id>/policy/create", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Receptionist"])
def create_policy(patient_id):
    """Registers a new insurance coverage policy card for a patient."""
    pat_service = PatientService()
    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("patients.index"))

    if request.method == "POST":
        provider_name = request.form.get("provider_name")
        policy_number = request.form.get("policy_number")
        expiry_date = request.form.get("expiry_date")
        coverage_details = request.form.get("coverage_details")
        
        service = InsuranceService()
        policy, err = service.create_policy(
            patient_id=patient_id,
            provider_name=provider_name,
            policy_number=policy_number,
            expiry_date=expiry_date,
            coverage_details=coverage_details,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Insurance policy {policy_number} registered successfully.", "success")
            return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("insurance/form.html", patient=patient)

@insurance_bp.route("/appointment/<int:appointment_id>/claim/file", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Receptionist"])
def file_claim(appointment_id):
    """Submits a new insurance billing claim for a completed appointment."""
    appt_service = AppointmentService()
    appt = appt_service.get_appointment_by_id(appointment_id)
    if not appt:
        flash("Appointment record not found.", "danger")
        return redirect(url_for("appointments.index"))
        
    insurance_service = InsuranceService()
    policies = insurance_service.get_patient_policies(appt.patient_id)
    
    if not policies:
        flash("Patient has no active insurance policies registered. Please add a policy first.", "warning")
        return redirect(url_for("insurance.create_policy", patient_id=appt.patient_id))

    if request.method == "POST":
        policy_id = request.form.get("policy_id", type=int)
        amount_billed = request.form.get("amount_billed", type=float)
        
        claim, err = insurance_service.file_claim(
            appointment_id=appointment_id,
            policy_id=policy_id,
            amount_billed=amount_billed,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Insurance claim filed successfully for Amount: ${amount_billed:.2f}.", "success")
            return redirect(url_for("insurance.index"))

    return render_template("insurance/claim_form.html", appointment=appt, policies=policies)

@insurance_bp.route("/claim/<int:claim_id>/adjudicate", methods=["POST"])
@login_required
@role_required(["Administrator"])
def adjudicate(claim_id):
    """Processes, approves or denies a billing claim."""
    status = request.form.get("status")
    approved_amount = request.form.get("approved_amount", 0.0, type=float)
    notes = request.form.get("notes")
    
    service = InsuranceService()
    claim, err = service.adjudicate_claim(
        claim_id=claim_id,
        approved_amount=approved_amount,
        status=status,
        notes=notes,
        user_id=session.get("user_id")
    )
    
    if err:
        flash(err, "danger")
    else:
        flash(f"Claim ID #{claim_id} processed successfully. Status: {status}.", "success")
        
    return redirect(url_for("insurance.index"))
