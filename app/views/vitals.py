from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from app.services.vital_service import VitalService
from app.models.vital import VitalRecord
from app.models.patient import Patient
from app.utils.decorators import login_required, role_required
from app.utils.helpers import get_client_ip
from app import db
from datetime import datetime

vitals_bp = Blueprint("vitals", __name__, url_prefix="/vitals")
vital_service = VitalService()

@vitals_bp.route("/", methods=["GET"])
@login_required
def index():
    """Lists vital records with pagination and filtering options."""
    patient_id = request.args.get("patient_id", "")
    m_type = request.args.get("measurement_type", "")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    # Scope for patients
    if user_role == "Patient":
        patient = db.session.query(Patient).filter_by(user_id=user_id).first()
        if patient:
            patient_id = str(patient.id)
        else:
            return render_template(
                "vitals/index.html",
                pagination=None, patients=[],
                patient_id="", measurement_type=""
            )
            
    q = db.session.query(VitalRecord).join(Patient)
    
    if patient_id:
        q = q.filter(VitalRecord.patient_id == int(patient_id))
    if m_type:
        q = q.filter(VitalRecord.measurement_type == m_type)
        
    pagination = q.order_by(VitalRecord.recorded_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    patients = db.session.query(Patient).filter_by(status="Active").all()
    
    return render_template(
        "vitals/index.html",
        pagination=pagination,
        patients=patients,
        patient_id=patient_id,
        measurement_type=m_type
    )


@vitals_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator", "Doctor", "Receptionist")
def create():
    """Registers a vital measurement entry for a patient."""
    patients = db.session.query(Patient).filter_by(status="Active").all()
    
    # Auto-fill patient if passed in query string
    patient_id = request.args.get("patient_id", type=int)
    mapped_patient = db.session.get(Patient, patient_id) if patient_id else None
    
    if request.method == "POST":
        p_id = patient_id or request.form.get("patient_id")
        measurement_type = request.form.get("measurement_type")
        value = request.form.get("value")
        notes = request.form.get("notes")
        
        if not p_id or not measurement_type or not value:
            flash("Patient, measurement type, and value are required.", "error")
            return render_template("vitals/form.html", patients=patients, mapped_patient=mapped_patient)
            
        # Assign units based on type
        units_map = {
            "Height": "cm",
            "Weight": "kg",
            "Temperature": "C",
            "SystolicBP": "mmHg",
            "DiastolicBP": "mmHg",
            "HeartRate": "bpm",
            "BloodGlucose": "mg/dL"
        }
        unit = units_map.get(measurement_type, "")
        
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        vital, err = vital_service.create_vital_record(
            patient_id=int(p_id),
            measurement_type=measurement_type,
            value=value,
            unit=unit,
            recorded_date=datetime.utcnow(),
            recorded_by_id=session.get("user_id"),
            notes=notes,
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("vitals/form.html", patients=patients, mapped_patient=mapped_patient)
            
        flash(f"Logged vital sign {vital.measurement_type} as {vital.value} {vital.unit} ({vital.status}).", "success")
        return redirect(url_for("vitals.index", patient_id=p_id))
        
    return render_template("vitals/form.html", patients=patients, mapped_patient=mapped_patient)


@vitals_bp.route("/patient/<int:patient_id>/trends", methods=["GET"])
@login_required
def trends(patient_id):
    """Calculates and displays health trends for physical measurements using Pandas/NumPy."""
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    patient = db.session.get(Patient, patient_id)
    if not patient:
        flash("Patient not found.", "error")
        return redirect(url_for("vitals.index"))
        
    if user_role == "Patient" and patient.user_id != user_id:
        abort(403)
        
    # Supported trends
    types = ["Weight", "Temperature", "HeartRate", "BloodGlucose", "SystolicBP", "DiastolicBP"]
    trends_data = {}
    
    for t in types:
        trends_data[t] = vital_service.get_vital_trends(patient_id, t)
        
    return render_template(
        "vitals/trends.html",
        patient=patient,
        trends=trends_data
    )


@vitals_bp.route("/patient/<int:patient_id>/trends/json", methods=["GET"])
@login_required
def trends_json(patient_id):
    """API endpoint returning vital sign data series for JavaScript charting engines."""
    user_role = session.get("user_role")
    user_id = session.get("user_id")
    
    patient = db.session.get(Patient, patient_id)
    if not patient or (user_role == "Patient" and patient.user_id != user_id):
        return jsonify({"error": "Unauthorized"}), 403
        
    measurement_type = request.args.get("type", "Weight")
    data = vital_service.get_vital_trends(patient_id, measurement_type)
    return jsonify(data)
