from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.department_service import DepartmentService
from app.models.department import Department
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip

departments_bp = Blueprint("departments", __name__, url_prefix="/departments")
department_service = DepartmentService()

@departments_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists clinical departments with search and pagination support."""
    query = request.args.get("query", "")
    status = request.args.get("status", "Active")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    pagination = department_service.search_departments_paginated(
        query=query,
        status=status,
        page=page,
        per_page=per_page
    )
    
    return render_template(
        "departments/index.html",
        pagination=pagination,
        query=query,
        status=status
    )


@departments_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator")
def create():
    """Creates a new clinical department profile."""
    if request.method == "POST":
        name = request.form.get("name")
        code = request.form.get("code")
        description = request.form.get("description")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        dept, err = department_service.create_department(
            name=name,
            code=code,
            description=description,
            user_id=session.get("user_id"),
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("departments/form.html", department=None)
            
        flash(f"Department {dept.name} ({dept.code}) created successfully.", "success")
        return redirect(url_for("departments.index"))
        
    return render_template("departments/form.html", department=None)


@departments_bp.route("/<int:department_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("Administrator")
def edit(department_id):
    """Modifies an existing department profile."""
    dept = department_service.session.get(Department, department_id)
    if not dept:
        flash("Department not found.", "error")
        return redirect(url_for("departments.index"))
        
    if request.method == "POST":
        name = request.form.get("name")
        code = request.form.get("code")
        description = request.form.get("description")
        status = request.form.get("status", "Active")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        updated, err = department_service.update_department(
            department_id=department_id,
            name=name,
            code=code,
            description=description,
            status=status,
            user_id=session.get("user_id"),
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("departments/form.html", department=dept)
            
        flash(f"Department {updated.name} updated successfully.", "success")
        return redirect(url_for("departments.index"))
        
    return render_template("departments/form.html", department=dept)


@departments_bp.route("/<int:department_id>/deactivate", methods=["POST"])
@login_required
@role_required("Administrator")
def deactivate(department_id):
    """Soft deactivates a department."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = department_service.deactivate_department(department_id, session.get("user_id"), ip, agent)
    if success:
        flash("Department deactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("departments.index"))


@departments_bp.route("/<int:department_id>/activate", methods=["POST"])
@login_required
@role_required("Administrator")
def activate(department_id):
    """Re-activates a department."""
    ip = get_client_ip()
    agent = request.headers.get("User-Agent")
    success, err = department_service.activate_department(department_id, session.get("user_id"), ip, agent)
    if success:
        flash("Department reactivated successfully.", "success")
    else:
        flash(err, "error")
    return redirect(url_for("departments.index"))
