from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app.services.prescription_service import PrescriptionService
from app.models.prescription import Prescription
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.medicine import Medicine
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip
from app import db
from datetime import date

prescriptions_bp = Blueprint("prescriptions", __name__, url_prefix="/prescriptions")
prescription_service = PrescriptionService()

@prescriptions_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists prescriptions with search and filters, scoped by user roles."""
    query = request.args.get("query", "")
    doctor_id = request.args.get("doctor_id", "")
    patient_id = request.args.get("patient_id", "")
    status = request.args.get("status", "")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    # Restrict patient scoping
    if user_role == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=user_id).first()
        if patient:
            patient_id = str(patient.id)
        else:
            return render_template(
                "prescriptions/index.html",
                pagination=None, doctors=[], patients=[],
                query="", doctor_id="", patient_id="", status=""
            )
            
    # Restrict doctor scoping
    if user_role == "Doctor":
        doctor = db.session.query(Doctor).filter_by(user_id=user_id).first()
        if doctor:
            doctor_id = str(doctor.id)
            
    pagination = prescription_service.search_prescriptions_paginated(
        query=query,
        patient_id=patient_id or None,
        doctor_id=doctor_id or None,
        status=status or None,
        page=page,
        per_page=per_page
    )
    
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    patients = db.session.query(Patient).filter_by(status="Active").all()
    
    return render_template(
        "prescriptions/index.html",
        pagination=pagination,
        doctors=doctors,
        patients=patients,
        query=query,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status=status
    )


@prescriptions_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Doctor")
def create():
    """Creates a new prescription, parsing dynamic array items."""
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    # Prep dropdown data
    patients = db.session.query(Patient).filter_by(status="Active").all()
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    medicines = db.session.query(Medicine).filter_by(status="Active").all()
    
    # Auto-fill patient if passed from a health consult log
    patient_id = request.args.get("patient_id", type=int)
    mapped_patient = db.session.get(Patient, patient_id) if patient_id else None
    
    mapped_doctor = None
    if user_role == "Doctor":
        mapped_doctor = db.session.query(Doctor).filter_by(user_id=user_id).first()
        
    if request.method == "POST":
        p_id = patient_id or request.form.get("patient_id")
        d_id = mapped_doctor.id if mapped_doctor else request.form.get("doctor_id")
        notes = request.form.get("notes")
        
        # Extract medicine arrays from dynamic form
        med_ids = request.form.getlist("medicine_ids[]")
        dosages = request.form.getlist("dosages[]")
        frequencies = request.form.getlist("frequencies[]")
        durations = request.form.getlist("durations[]")
        instructions = request.form.getlist("instructions[]")
        
        if not p_id or not d_id or not med_ids:
            flash("Patient, Doctor, and at least one medication are required.", "error")
            return render_template(
                "prescriptions/form.html",
                patients=patients, doctors=doctors, medicines=medicines,
                mapped_patient=mapped_patient, mapped_doctor=mapped_doctor
            )
            
        # Structure items list for service
        items_list = []
        try:
            for idx in range(len(med_ids)):
                items_list.append({
                    "medicine_id": med_ids[idx],
                    "dosage": dosages[idx],
                    "frequency": frequencies[idx],
                    "duration": durations[idx],
                    "instructions": instructions[idx] if idx < len(instructions) else ""
                })
        except Exception as ex:
            flash(f"Invalid prescription lines formatting: {ex}", "error")
            return render_template(
                "prescriptions/form.html",
                patients=patients, doctors=doctors, medicines=medicines,
                mapped_patient=mapped_patient, mapped_doctor=mapped_doctor
            )
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        prescription, err = prescription_service.create_prescription(
            patient_id=int(p_id),
            doctor_id=int(d_id),
            date_prescribed=date.today(),
            items=items_list,
            notes=notes,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template(
                "prescriptions/form.html",
                patients=patients, doctors=doctors, medicines=medicines,
                mapped_patient=mapped_patient, mapped_doctor=mapped_doctor
            )
            
        flash(f"Prescription created successfully.", "success")
        return redirect(url_for("prescriptions.index"))
        
    return render_template(
        "prescriptions/form.html",
        patients=patients, doctors=doctors, medicines=medicines,
        mapped_patient=mapped_patient, mapped_doctor=mapped_doctor
    )


@prescriptions_bp.route("/<int:prescription_id>", methods=["GET"])
@login_required
def detail(prescription_id):
    """Displays a single prescription details card with lines."""
    prescription = prescription_service.session.get(Prescription, prescription_id)
    if not prescription:
        flash("Prescription not found.", "error")
        return redirect(url_for("prescriptions.index"))
        
    # Enforce patient restriction
    if session.get("user_role") == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=session.get("user_id")).first()
        if not patient or prescription.patient_id != patient.id:
            abort(403)
            
    return render_template("prescriptions/detail.html", prescription=prescription)


@prescriptions_bp.route("/<int:prescription_id>/cancel", methods=["POST"])
@login_required
@role_required("Administrator", "Doctor")
def cancel(prescription_id):
    """Cancels a prescription record."""
    prescription = prescription_service.session.get(Prescription, prescription_id)
    if not prescription:
        flash("Prescription not found.", "error")
        return redirect(url_for("prescriptions.index"))
        
    # Doctor auth check: doctors can only cancel their own prescriptions
    if session.get("user_role") == "Doctor":
        doctor = db.session.query(Doctor).filter_by(user_id=session.get("user_id")).first()
        if not doctor or prescription.doctor_id != doctor.id:
            flash("Unauthorized. You may only cancel prescriptions you authored.", "error")
            return redirect(url_for("prescriptions.index"))
            
    prescription.cancel()
    
    # Audit log
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    from app.models.audit import AuditLog
    log = AuditLog(
        user_id=session.get("user_id"),
        action="CANCEL",
        module="Prescriptions",
        record_id=prescription.id,
        description=f"Cancelled prescription ID {prescription.id}",
        ip_address=ip,
        user_agent=agent
    )
    db.session.add(log)
    db.session.commit()
    
    flash("Prescription cancelled.", "success")
    return redirect(url_for("prescriptions.detail", prescription_id=prescription_id))
