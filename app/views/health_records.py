from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app.services.health_record_service import HealthRecordService
from app.models.health_record import HealthRecord
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip
from app import db

health_records_bp = Blueprint("health_records", __name__, url_prefix="/health-records")
health_record_service = HealthRecordService()

@health_records_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists consultation logs with search filters, scoped by roles."""
    query = request.args.get("query", "")
    doctor_id = request.args.get("doctor_id", "")
    patient_id = request.args.get("patient_id", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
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
                "health_records/index.html",
                pagination=None, doctors=[], patients=[],
                query="", doctor_id="", patient_id="", date_from="", date_to=""
            )
            
    # Restrict doctor scoping
    if user_role == "Doctor":
        doctor = db.session.query(Doctor).filter_by(user_id=user_id).first()
        if doctor:
            doctor_id = str(doctor.id)
            
    pagination = health_record_service.search_health_records_paginated(
        query=query,
        patient_id=patient_id or None,
        doctor_id=doctor_id or None,
        date_from=date_from or None,
        date_to=date_to or None,
        page=page,
        per_page=per_page
    )
    
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    patients = db.session.query(Patient).filter_by(status="Active").all()
    
    return render_template(
        "health_records/index.html",
        pagination=pagination,
        doctors=doctors,
        patients=patients,
        query=query,
        doctor_id=doctor_id,
        patient_id=patient_id,
        date_from=date_from,
        date_to=date_to
    )


@health_records_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Doctor")
def create():
    """Logs a new clinical consultation note, completing the linked appointment."""
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    # Pre-populate fields if linked to a scheduled appointment
    appt_id = request.args.get("appointment_id", type=int)
    appointment = None
    patient_id = None
    doctor_id = None
    
    if appt_id:
        appointment = db.session.get(Appointment, appt_id)
        if appointment:
            patient_id = appointment.patient_id
            doctor_id = appointment.doctor_id
            
    # If the user is a Doctor, link their logged-in doctor profile
    mapped_doctor = None
    if user_role == "Doctor":
        mapped_doctor = db.session.query(Doctor).filter_by(user_id=user_id).first()
        if mapped_doctor:
            doctor_id = mapped_doctor.id
            
    patients = db.session.query(Patient).filter_by(status="Active").all()
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    
    if request.method == "POST":
        p_id = patient_id or request.form.get("patient_id")
        d_id = doctor_id or request.form.get("doctor_id")
        visit_date = request.form.get("visit_date")
        symptoms = request.form.get("symptoms")
        observations = request.form.get("observations")
        treatment_notes = request.form.get("treatment_notes")
        follow_up_date = request.form.get("follow_up_date")
        
        if not p_id or not d_id or not visit_date or not symptoms or not observations or not treatment_notes:
            flash("All clinical fields are required.", "error")
            return render_template(
                "health_records/form.html",
                patients=patients, doctors=doctors,
                appointment=appointment, mapped_doctor=mapped_doctor, record=None
            )
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        record, err = health_record_service.create_health_record(
            patient_id=int(p_id),
            doctor_id=int(d_id),
            appointment_id=appt_id,
            visit_date=visit_date,
            symptoms=symptoms,
            observations=observations,
            treatment_notes=treatment_notes,
            recorded_by_id=user_id,
            follow_up_date=follow_up_date or None,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template(
                "health_records/form.html",
                patients=patients, doctors=doctors,
                appointment=appointment, mapped_doctor=mapped_doctor, record=None
            )
            
        flash("Clinical consultation record logged successfully.", "success")
        return redirect(url_for("health_records.index"))
        
    return render_template(
        "health_records/form.html",
        patients=patients, doctors=doctors,
        appointment=appointment, mapped_doctor=mapped_doctor, record=None
    )


@health_records_bp.route("/<int:record_id>", methods=["GET"])
@login_required
def detail(record_id):
    """Displays a single clinical record note detail card."""
    record = health_record_service.session.get(HealthRecord, record_id)
    if not record:
        flash("Consultation record not found.", "error")
        return redirect(url_for("health_records.index"))
        
    # Enforce patient restriction
    if session.get("user_role") == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=session.get("user_id")).first()
        if not patient or record.patient_id != patient.id:
            abort(403)
            
    return render_template("health_records/detail.html", record=record)


@health_records_bp.route("/<int:record_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Doctor")
def edit(record_id):
    """Modifies a logged clinical consult record."""
    record = health_record_service.session.get(HealthRecord, record_id)
    if not record:
        flash("Consultation record not found.", "error")
        return redirect(url_for("health_records.index"))
        
    # Doctor editing lock: Doctors can only edit logs they authored
    if session.get("user_role") == "Doctor":
        doctor = db.session.query(Doctor).filter_by(user_id=session.get("user_id")).first()
        if not doctor or record.doctor_id != doctor.id:
            flash("Unauthorized. You may only edit consultation notes you authored.", "error")
            return redirect(url_for("health_records.index"))
            
    if request.method == "POST":
        symptoms = request.form.get("symptoms")
        observations = request.form.get("observations")
        treatment_notes = request.form.get("treatment_notes")
        follow_up_date = request.form.get("follow_up_date")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = health_record_service.update_health_record(
            record_id=record_id,
            symptoms=symptoms,
            observations=observations,
            treatment_notes=treatment_notes,
            follow_up_date=follow_up_date or None,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("health_records/form.html", record=record, patients=[], doctors=[])
            
        flash("Consultation record updated successfully.", "success")
        return redirect(url_for("health_records.detail", record_id=record.id))
        
    return render_template("health_records/form.html", record=record, patients=[], doctors=[])
