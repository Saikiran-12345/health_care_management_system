from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.icd10_service import ICD10Service
from app.utils.decorators import login_required, role_required

icd10_bp = Blueprint("icd10", __name__, url_prefix="/icd10")

@icd10_bp.route("")
@login_required
def index():
    """Lists and searches through ICD-10 codes, triggering auto-seeding if empty."""
    service = ICD10Service()
    
    # Auto-seed standard codes if none exist in the database
    seeded, msg = service.seed_icd10_codes()
    if seeded > 0:
        flash(f"System directory initialized: {msg}", "info")
        
    query = request.args.get("query", "")
    category = request.args.get("category", "")
    page = request.args.get("page", 1, type=int)
    
    categories = service.get_categories()
    pagination = service.search_codes_paginated(
        query=query,
        category=category,
        page=page,
        per_page=15
    )
    
    return render_template(
        "icd10/index.html",
        pagination=pagination,
        categories=categories,
        query=query,
        category=category
    )

@icd10_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required(["Administrator"])
def create():
    """Allows administrators to manually register new clinical diagnostic codes."""
    if request.method == "POST":
        code = request.form.get("code")
        description = request.form.get("description")
        category = request.form.get("category")
        
        service = ICD10Service()
        code_obj, err = service.create_code(
            code=code,
            description=description,
            category=category,
            user_id=session.get("user_id")
        )
        
        if err:
            flash(err, "danger")
        else:
            flash(f"ICD-10 Code {code_obj.code} registered successfully.", "success")
            return redirect(url_for("icd10.index"))
            
    return render_template("icd10/form.html")
