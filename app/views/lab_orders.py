from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.lab_order_service import LabOrderService
from app.services.patient_service import PatientService
from app.services.doctor_service import DoctorService
from app.utils.decorators import login_required, role_required

lab_orders_bp = Blueprint("lab_orders", __name__, url_prefix="/lab-orders")

@lab_orders_bp.route("")
@login_required
def index():
    """Lists and searches through lab orders."""
    service = LabOrderService()
    query = request.args.get("query", "")
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    page = request.args.get("page", 1, type=int)

    pagination = service.search_lab_orders_paginated(
        query=query,
        status=status,
        priority=priority,
        page=page,
        per_page=15
    )

    return render_template(
        "lab_orders/index.html",
        pagination=pagination,
        query=query,
        status=status,
        priority=priority
    )

@lab_orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    """Displays detailed test parameters and findings for a laboratory order."""
    service = LabOrderService()
    order = service.get_lab_order_by_id(order_id)
    if not order:
        flash("Laboratory order record not found.", "danger")
        return redirect(url_for("lab_orders.index"))

    return render_template("lab_orders/detail.html", order=order)

@lab_orders_bp.route("/patient/<int:patient_id>/create", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def create(patient_id):
    """Orders a new diagnostic test for a patient."""
    pat_service = PatientService()
    patient = pat_service.get_patient_by_id(patient_id)
    if not patient:
        flash("Patient chart not found.", "danger")
        return redirect(url_for("patients.index"))

    doc_service = DoctorService()
    doctors = doc_service.get_all_doctors()

    if request.method == "POST":
        doctor_id = request.form.get("doctor_id")
        test_name = request.form.get("test_name")
        code = request.form.get("code")
        priority = request.form.get("priority", "Routine")
        instructions = request.form.get("instructions")
        
        service = LabOrderService()
        order, err = service.create_lab_order(
            patient_id=patient_id,
            doctor_id=doctor_id,
            test_name=test_name,
            code=code,
            priority=priority,
            instructions=instructions,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Laboratory order for '{test_name}' registered successfully.", "success")
            return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("lab_orders/form.html", patient=patient, doctors=doctors)

@lab_orders_bp.route("/<int:order_id>/results/add", methods=["GET", "POST"])
@login_required
@role_required(["Administrator", "Doctor"])
def add_result(order_id):
    """Logs a test parameter result for a laboratory order."""
    service = LabOrderService()
    order = service.get_lab_order_by_id(order_id)
    if not order:
        flash("Laboratory order not found.", "danger")
        return redirect(url_for("lab_orders.index"))

    if request.method == "POST":
        parameter_name = request.form.get("parameter_name")
        value = request.form.get("value", type=float)
        unit = request.form.get("unit")
        remarks = request.form.get("remarks")
        
        result, err = service.add_lab_result(
            order_id=order_id,
            parameter_name=parameter_name,
            value=value,
            unit=unit,
            remarks=remarks,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"Parameter '{parameter_name}' logged successfully.", "success")
            # If add another checkbox is not set, redirect to order detail
            if not request.form.get("add_another"):
                return redirect(url_for("lab_orders.detail", order_id=order_id))

    return render_template("lab_orders/results_form.html", order=order)
