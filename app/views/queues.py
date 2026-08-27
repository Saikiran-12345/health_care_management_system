from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.queue_service import QueueService
from app.services.patient_service import PatientService
from app.services.appointment_service import AppointmentService
from app.utils.decorators import login_required, role_required

queues_bp = Blueprint("queues", __name__, url_prefix="/queues")

@queues_bp.route("")
@login_required
@role_required(["Administrator", "Doctor", "Receptionist"])
def index():
    """Clinic queue waiting room dashboard console."""
    service = QueueService()
    active_queue = service.get_active_queue()
    wait_stats = service.calculate_average_wait_times()

    return render_template(
        "queues/index.html",
        queue=active_queue,
        stats=wait_stats
    )

@queues_bp.route("/check-in", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Receptionist"])
def check_in():
    """Checks a patient into the clinic queue."""
    pat_service = PatientService()
    patients = pat_service.get_all_patients()
    
    # If appointment_id is passed in URL
    appt_id = request.args.get("appointment_id", type=int)
    patient_id = request.args.get("patient_id", type=int)
    
    selected_appt = None
    if appt_id:
        appt_service = AppointmentService()
        selected_appt = appt_service.get_appointment_by_id(appt_id)
        if selected_appt:
            patient_id = selected_appt.patient_id

    if request.method == "POST":
        p_id = request.form.get("patient_id", type=int)
        a_id = request.form.get("appointment_id", type=int) or None
        priority = request.form.get("triage_priority", "Normal")
        notes = request.form.get("notes")
        
        service = QueueService()
        entry, err = service.check_in_patient(
            patient_id=p_id,
            appointment_id=a_id,
            triage_priority=priority,
            notes=notes,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash("Patient checked in and added to queue successfully.", "success")
            return redirect(url_for("queues.index"))

    return render_template(
        "queues/triage_form.html",
        patients=patients,
        patient_id=patient_id,
        appointment_id=appt_id,
        appointment=selected_appt
    )

@queues_bp.route("/<int:entry_id>/start-consult", methods=["POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def start_consult(entry_id):
    """Moves patient from waitlist into consultation room."""
    service = QueueService()
    entry, err = service.start_consultation(entry_id, user_id=session.get("user_id"))
    if err:
        flash(err, "danger")
    else:
        flash("Consultation session started.", "success")
    return redirect(url_for("queues.index"))

@queues_bp.route("/<int:entry_id>/discharge", methods=["POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def discharge(entry_id):
    """Concludes clinical consultation session and discharges patient."""
    service = QueueService()
    entry, err = service.discharge_patient(entry_id, user_id=session.get("user_id"))
    if err:
        flash(err, "danger")
    else:
        flash("Patient discharged and visit logged.", "success")
    return redirect(url_for("queues.index"))
