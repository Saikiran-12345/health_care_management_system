from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.doctor_service import DoctorService
from app.services.auth_service import AuthService
from app.models.doctor import Doctor
from app.models.department import Department
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip
from app import db
import json

doctors_bp = Blueprint("doctors", __name__, url_prefix="/doctors")
doctor_service = DoctorService()
auth_service = AuthService()

@doctors_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists doctors with keyword search and department filters."""
    query = request.args.get("query", "")
    dept_id = request.args.get("department_id", "")
    status = request.args.get("status", "Active")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    # Query paginated list
    pagination = doctor_service.search_doctors_paginated(
        query=query,
        department_id=dept_id or None,
        status=status,
        page=page,
        per_page=per_page
    )
    
    # Fetch all active departments for selection dropdown
    departments = db.session.query(Department).filter_by(status="Active").all()
    
    return render_template(
        "doctors/index.html",
        pagination=pagination,
        departments=departments,
        query=query,
        department_id=dept_id,
        status=status
    )


@doctors_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator")
def create():
    """Registers a doctor and auto-provisions their system user account."""
    departments = db.session.query(Department).filter_by(status="Active").all()
    
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        specialization = request.form.get("specialization")
        department_id = request.form.get("department_id")
        license_reference = request.form.get("license_reference")
        
        # User details for doctor login
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if not name or not email or not phone or not specialization or not department_id or not license_reference:
            flash("All fields are required.", "error")
            return render_template("doctors/form.html", doctor=None, departments=departments)
            
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("doctors/form.html", doctor=None, departments=departments)
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        # 1. Register User account for doctor
        user, u_err = auth_service.register_user(
            name=name,
            email=email,
            password=password or "Doctor123", # default password if empty
            role="Doctor",
            status="Active",
            ip_address=ip,
            user_agent=agent
        )
        
        if u_err:
            flash(f"Failed to create doctor login: {u_err}", "error")
            return render_template("doctors/form.html", doctor=None, departments=departments)
            
        # 2. Create Doctor profile linked to user account
        doctor, d_err = doctor_service.create_doctor(
            name=name,
            email=email,
            phone=phone,
            specialization=specialization,
            department_id=int(department_id),
            license_reference=license_reference,
            status="Active",
            user_id=user.id,
            ip_address=ip,
            user_agent=agent
        )
        
        if d_err:
            # Rollback User creation if doctor profile registration fails
            db.session.delete(user)
            db.session.commit()
            flash(f"Failed to create doctor profile: {d_err}", "error")
            return render_template("doctors/form.html", doctor=None, departments=departments)
            
        flash(f"Doctor {doctor.name} registered successfully.", "success")
        return redirect(url_for("doctors.index"))
        
    return render_template("doctors/form.html", doctor=None, departments=departments)


@doctors_bp.route("/<int:doctor_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Doctor")
def edit(doctor_id):
    """Modifies doctor details and updates their weekly availability schedule."""
    doctor = doctor_service.session.get(Doctor, doctor_id)
    if not doctor:
        flash("Doctor profile not found.", "error")
        return redirect(url_for("doctors.index"))
        
    # Standard Doctors can only edit their own profile details
    if session.get("user_role") == "Doctor" and doctor.user_id != session.get("user_id"):
        flash("Unauthorized. You can only update your own schedule.", "error")
        return redirect(url_for("dashboard.index"))
        
    departments = db.session.query(Department).filter_by(status="Active").all()
    
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        specialization = request.form.get("specialization")
        department_id = request.form.get("department_id")
        license_reference = request.form.get("license_reference")
        
        # Parse availability schedule from checklist inputs
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        schedule = {}
        for d in days:
            if request.form.get(f"day_{d}"):
                start = request.form.get(f"{d}_start", "09:00")
                end = request.form.get(f"{d}_end", "17:00")
                schedule[d] = [f"{start}-{end}"]
                
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = doctor_service.update_doctor(
            doctor_id=doctor_id,
            name=name,
            email=email,
            phone=phone,
            specialization=specialization,
            department_id=int(department_id),
            license_reference=license_reference,
            status=request.form.get("status", "Active"),
            availability=schedule,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("doctors/form.html", doctor=doctor, departments=departments)
            
        # Update name/email in corresponding User model
        if updated.user:
            updated.user.name = name.strip()
            updated.user.email = email.lower().strip()
            db.session.commit()
            
        flash(f"Doctor profile for Dr. {updated.name} updated successfully.", "success")
        return redirect(url_for("doctors.index"))
        
    return render_template("doctors/form.html", doctor=doctor, departments=departments)


@doctors_bp.route("/<int:doctor_id>/deactivate", methods=["POST"])
@login_required
@role_required("Administrator")
def deactivate(doctor_id):
    """Deactivates a doctor's active profile."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = doctor_service.deactivate_doctor(doctor_id, ip, agent)
    if success:
        # Also deactivate linked user login
        doctor = doctor_service.session.get(Doctor, doctor_id)
        if doctor and doctor.user:
            doctor.user.status = "Inactive"
            db.session.commit()
        flash("Doctor profile deactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("doctors.index"))


@doctors_bp.route("/<int:doctor_id>/activate", methods=["POST"])
@login_required
@role_required("Administrator")
def activate(doctor_id):
    """Activates a doctor's profile."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = doctor_service.activate_doctor(doctor_id, ip, agent)
    if success:
        doctor = doctor_service.session.get(Doctor, doctor_id)
        if doctor and doctor.user:
            doctor.user.status = "Active"
            db.session.commit()
        flash("Doctor profile activated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("doctors.index"))
