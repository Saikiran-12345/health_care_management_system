from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.medicine_service import MedicineService
from app.models.medicine import Medicine
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip

medicines_bp = Blueprint("medicines", __name__, url_prefix="/medicines")
medicine_service = MedicineService()

@medicines_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists medicines with search keywords and status filters."""
    query = request.args.get("query", "")
    status = request.args.get("status", "Active")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    pagination = medicine_service.search_medicines_paginated(
        query=query,
        status=status,
        page=page,
        per_page=per_page
    )
    
    return render_template(
        "medicines/index.html",
        pagination=pagination,
        query=query,
        status=status
    )


@medicines_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def create():
    """Adds a new medicine catalog item."""
    if request.method == "POST":
        medicine_code = request.form.get("medicine_code")
        name = request.form.get("name")
        generic_name = request.form.get("generic_name")
        dosage = request.form.get("dosage_description")
        form = request.form.get("form")
        notes = request.form.get("notes")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        med, err = medicine_service.create_medicine(
            medicine_code=medicine_code,
            name=name,
            generic_name=generic_name,
            dosage_description=dosage,
            form=form,
            notes=notes,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("medicines/form.html", medicine=None)
            
        flash(f"Medicine {med.name} ({med.medicine_code}) registered successfully.", "success")
        return redirect(url_for("medicines.index"))
        
    return render_template("medicines/form.html", medicine=None)


@medicines_bp.route("/<int:medicine_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def edit(medicine_id):
    """Modifies an existing medicine catalog record."""
    med = medicine_service.session.get(Medicine, medicine_id)
    if not med:
        flash("Medicine not found.", "error")
        return redirect(url_for("medicines.index"))
        
    if request.method == "POST":
        name = request.form.get("name")
        generic_name = request.form.get("generic_name")
        dosage = request.form.get("dosage_description")
        form = request.form.get("form")
        status = request.form.get("status", "Active")
        notes = request.form.get("notes")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = medicine_service.update_medicine(
            medicine_id=medicine_id,
            name=name,
            generic_name=generic_name,
            dosage_description=dosage,
            form=form,
            status=status,
            notes=notes,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("medicines/form.html", medicine=med)
            
        flash(f"Medicine {updated.name} updated successfully.", "success")
        return redirect(url_for("medicines.index"))
        
    return render_template("medicines/form.html", medicine=med)


@medicines_bp.route("/<int:medicine_id>/deactivate", methods=["POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def deactivate(medicine_id):
    """Soft deactivates a medicine catalog item."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = medicine_service.deactivate_medicine(medicine_id, ip, agent)
    if success:
        flash("Medicine deactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("medicines.index"))


@medicines_bp.route("/<int:medicine_id>/activate", methods=["POST"])
@login_required
@role_required("Administrator", "Receptionist", "Doctor")
def activate(medicine_id):
    """Re-activates a medicine catalog item."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = medicine_service.activate_medicine(medicine_id, ip, agent)
    if success:
        flash("Medicine reactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("medicines.index"))
