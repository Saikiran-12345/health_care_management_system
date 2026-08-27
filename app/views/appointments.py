from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.appointment_service import AppointmentService
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.department import Department
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip
from app import db

appointments_bp = Blueprint("appointments", __name__, url_prefix="/appointments")
appointment_service = AppointmentService()

@appointments_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists appointments with filters for patient, doctor, department, and status."""
    query = request.args.get("query", "")
    doctor_id = request.args.get("doctor_id", "")
    patient_id = request.args.get("patient_id", "")
    dept_id = request.args.get("department_id", "")
    status = request.args.get("status", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    # Enforce patient scoping
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    if user_role == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=user_id).first()
        if patient:
            patient_id = str(patient.id)
        else:
            # If no mapped patient profile, return empty list
            return render_template(
                "appointments/index.html",
                pagination=None,
                doctors=[], patients=[], departments=[],
                query="", doctor_id="", patient_id="", department_id="", status="", date_from="", date_to=""
            )
            
    # Enforce doctor scoping
    if user_role == "Doctor":
        doctor = db.session.query(Doctor).filter_by(user_id=user_id).first()
        if doctor:
            doctor_id = str(doctor.id)
            
    # Query paginated appointments
    pagination = appointment_service.search_appointments_paginated(
        query=query,
        patient_id=patient_id or None,
        doctor_id=doctor_id or None,
        department_id=dept_id or None,
        status=status or None,
        date_from=date_from or None,
        date_to=date_to or None,
        page=page,
        per_page=per_page
    )
    
    # Load selections for filter dropdowns
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    patients = db.session.query(Patient).filter_by(status="Active").all()
    departments = db.session.query(Department).filter_by(status="Active").all()
    
    return render_template(
        "appointments/index.html",
        pagination=pagination,
        doctors=doctors,
        patients=patients,
        departments=departments,
        query=query,
        doctor_id=doctor_id,
        patient_id=patient_id,
        department_id=dept_id,
        status=status,
        date_from=date_from,
        date_to=date_to
    )


@appointments_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist", "Patient")
def create():
    """Schedules a new doctor appointment."""
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    # Fetch lists for drop downs
    patients = db.session.query(Patient).filter_by(status="Active").all()
    doctors = db.session.query(Doctor).filter_by(status="Active").all()
    departments = db.session.query(Department).filter_by(status="Active").all()
    
    # If the scheduler is a Patient, force they select themselves
    mapped_patient = None
    if user_role == "Patient":
        mapped_patient = db.session.query(Patient).filter_by(user_id=user_id).first()
        if not mapped_patient:
            flash("No patient profile linked to this user account. Cannot book appointment.", "error")
            return redirect(url_for("dashboard.index"))
            
    if request.method == "POST":
        patient_id = mapped_patient.id if mapped_patient else request.form.get("patient_id")
        doctor_id = request.form.get("doctor_id")
        appointment_date = request.form.get("appointment_date")
        time_slot = request.form.get("time_slot")
        reason = request.form.get("reason")
        notes = request.form.get("notes")
        
        if not patient_id or not doctor_id or not appointment_date or not time_slot or not reason:
            flash("All fields are required.", "error")
            return render_template(
                "appointments/form.html",
                patients=patients, doctors=doctors, departments=departments,
                mapped_patient=mapped_patient, appointment=None
            )
            
        doc = db.session.get(Doctor, int(doctor_id))
        department_id = doc.department_id if doc else None
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        appt, err = appointment_service.create_appointment(
            patient_id=int(patient_id),
            doctor_id=int(doctor_id),
            department_id=department_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            reason=reason,
            notes=notes,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template(
                "appointments/form.html",
                patients=patients, doctors=doctors, departments=departments,
                mapped_patient=mapped_patient, appointment=None
            )
            
        flash("Appointment scheduled successfully.", "success")
        return redirect(url_for("appointments.index"))
        
    return render_template(
        "appointments/form.html",
        patients=patients, doctors=doctors, departments=departments,
        mapped_patient=mapped_patient, appointment=None
    )


@appointments_bp.route("/<int:appointment_id>/reschedule", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist", "Patient")
def reschedule(appointment_id):
    """Reschedules an active appointment."""
    appt = appointment_service.session.get(Appointment, appointment_id)
    if not appt:
        flash("Appointment not found.", "error")
        return redirect(url_for("appointments.index"))
        
    # Enforce patient restriction
    if session.get("user_role") == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=session.get("user_id")).first()
        if not patient or appt.patient_id != patient.id:
            flash("Unauthorized. You can only reschedule your own appointments.", "error")
            return redirect(url_for("appointments.index"))
            
    if request.method == "POST":
        appointment_date = request.form.get("appointment_date")
        time_slot = request.form.get("time_slot")
        
        if not appointment_date or not time_slot:
            flash("Date and time slot are required.", "error")
            return render_template("appointments/reschedule.html", appointment=appt)
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = appointment_service.reschedule_appointment(
            appointment_id=appointment_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("appointments/reschedule.html", appointment=appt)
            
        flash("Appointment rescheduled successfully.", "success")
        return redirect(url_for("appointments.index"))
        
    return render_template("appointments/reschedule.html", appointment=appt)


@appointments_bp.route("/<int:appointment_id>/cancel", methods=["POST"])
@login_required
def cancel(appointment_id):
    """Cancels an appointment."""
    reason = request.form.get("cancellation_reason", "")
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    
    appt = appointment_service.session.get(Appointment, appointment_id)
    if not appt:
        flash("Appointment not found.", "error")
        return redirect(url_for("appointments.index"))
        
    # Patient role checks
    if session.get("user_role") == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=session.get("user_id")).first()
        if not patient or appt.patient_id != patient.id:
            flash("Unauthorized access.", "error")
            return redirect(url_for("appointments.index"))
            
    success, err = appointment_service.update_status(
        appointment_id=appointment_id,
        status="Cancelled",
        notes=f"Cancelled: {reason}" if reason else "Cancelled by user.",
        ip_address=ip,
        user_agent=agent
    )
    
    if success:
        flash("Appointment cancelled successfully.", "success")
    else:
        flash(err, "error")
        
    return redirect(url_for("appointments.index"))


@appointments_bp.route("/<int:appointment_id>/status", methods=["POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def update_status(appointment_id):
    """Updates the status of an appointment (e.g. mark Confirmed, No-show)."""
    status = request.form.get("status")
    notes = request.form.get("notes", "")
    
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    
    success, err = appointment_service.update_status(
        appointment_id=appointment_id,
        status=status,
        notes=notes,
        ip_address=ip,
        user_agent=agent
    )
    
    if success:
        flash(f"Appointment status updated to {status}.", "success")
    else:
        flash(err, "error")
        
    return redirect(url_for("appointments.index"))
