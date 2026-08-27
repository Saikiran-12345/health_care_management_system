from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.patient_service import PatientService
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip

patients_bp = Blueprint("patients", __name__, url_prefix="/patients")
patient_service = PatientService()

@patients_bp.route("/", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor", "Receptionist")
def index():
    """Lists patients with search query, status filter, and pagination support."""
    query = request.args.get("query", "")
    status = request.args.get("status", "Active")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    # Query paginated patients list
    pagination = patient_service.search_patients_paginated(
        query=query,
        status=status,
        page=page,
        per_page=per_page
    )
    
    return render_template(
        "patients/index.html",
        pagination=pagination,
        query=query,
        status=status
    )


@patients_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist")
def create():
    """Creates a new patient profile record."""
    if request.method == "POST":
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        dob = request.form.get("dob")
        gender = request.form.get("gender")
        phone = request.form.get("phone")
        email = request.form.get("email")
        address = request.form.get("address")
        emergency_name = request.form.get("emergency_contact_name")
        emergency_phone = request.form.get("emergency_contact_phone")
        emergency_rel = request.form.get("emergency_contact_relationship")
        blood_group = request.form.get("blood_group")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        patient, err = patient_service.create_patient(
            first_name=first_name,
            last_name=last_name,
            dob=dob,
            gender=gender,
            phone=phone,
            email=email,
            address=address,
            emergency_name=emergency_name,
            emergency_phone=emergency_phone,
            emergency_rel=emergency_rel,
            blood_group=blood_group,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("patients/form.html", patient=None)
            
        flash(f"Patient {patient.full_name} created successfully with code: {patient.patient_code}.", "success")
        return redirect(url_for("patients.detail", patient_id=patient.id))
        
    return render_template("patients/form.html", patient=None)


@patients_bp.route("/<int:patient_id>", methods=["GET"])
@login_required
def detail(patient_id):
    """Displays a single patient details profile, vitals trends, and medical timeline history."""
    # Patient role can only view their own detail page
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    patient = patient_service.session.get(Patient, patient_id)
    if not patient:
        flash("Patient profile not found.", "error")
        return redirect(url_for("patients.index"))
        
    if user_role == "Patient":
        if patient.user_id != user_id:
            flash("Unauthorized access. You may only view your own records.", "error")
            return redirect(url_for("dashboard.index"))
            
    # Fetch medical history timeline
    history_timeline = patient_service.get_patient_history(patient_id)
    
    # Fetch latest vitals summary
    from app.services.vital_service import VitalService
    vitals_summary = VitalService().get_patient_vitals_summary(patient_id)
    
    return render_template(
        "patients/detail.html",
        patient=patient,
        timeline=history_timeline,
        vitals_summary=vitals_summary
    )


@patients_bp.route("/<int:patient_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def edit(patient_id):
    """Modifies an existing patient profile."""
    patient = patient_service.session.get(Patient, patient_id)
    if not patient:
        flash("Patient not found.", "error")
        return redirect(url_for("patients.index"))
        
    if request.method == "POST":
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        dob = request.form.get("dob")
        gender = request.form.get("gender")
        phone = request.form.get("phone")
        email = request.form.get("email")
        address = request.form.get("address")
        emergency_name = request.form.get("emergency_contact_name")
        emergency_phone = request.form.get("emergency_contact_phone")
        emergency_rel = request.form.get("emergency_contact_relationship")
        blood_group = request.form.get("blood_group")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = patient_service.update_patient(
            patient_id=patient_id,
            first_name=first_name,
            last_name=last_name,
            dob=dob,
            gender=gender,
            phone=phone,
            email=email,
            address=address,
            emergency_name=emergency_name,
            emergency_phone=emergency_phone,
            emergency_rel=emergency_rel,
            blood_group=blood_group,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("patients/form.html", patient=patient)
            
        flash(f"Patient profile for {updated.full_name} updated successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=patient.id))
        
    return render_template("patients/form.html", patient=patient)


@patients_bp.route("/<int:patient_id>/deactivate", methods=["POST"])
@login_required
@role_required("Administrator", "Receptionist")
def deactivate(patient_id):
    """Soft deactivates patient record."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = patient_service.deactivate_patient(patient_id, ip, agent)
    if success:
        flash("Patient profile deactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("patients.detail", patient_id=patient_id))


@patients_bp.route("/<int:patient_id>/activate", methods=["POST"])
@login_required
@role_required("Administrator", "Receptionist")
def activate(patient_id):
    """Activates patient record."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = patient_service.activate_patient(patient_id, ip, agent)
    if success:
        flash("Patient profile activated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("patients.detail", patient_id=patient_id))
