from flask import Blueprint, render_template, request, Response, session, flash
from app.services.export_service import ExportService
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.models.department import Department
from app.models.vital import VitalRecord
from app.models.prescription import Prescription
from app.models.health_record import HealthRecord
from app.models.pipeline import PipelineRun
from app.utils.decorators import login_required, role_required
from app.utils.helpers import parse_date
from app import db
import pandas as pd

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")
export_service = ExportService()

@reports_bp.route("/", methods=["GET"])
@login_required
@role_required("Administrator", "Doctor", "Receptionist")
def index():
    """Renders the reports page, executing queries based on filters."""
    report_type = request.args.get("report_type", "Patient")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    status = request.args.get("status", "")
    doctor_id = request.args.get("doctor_id", "")
    patient_id = request.args.get("patient_id", "")
    dept_id = request.args.get("department_id", "")
    
    export_format = request.args.get("export", "")
    
    # 1. Fetch filter items for selection dropdowns
    doctors = db.session.query(Doctor).all()
    patients = db.session.query(Patient).all()
    departments = db.session.query(Department).all()
    
    results = []
    headers = []
    
    # 2. RUN REPORT QUERY BASED ON REPORT TYPE
    df = None
    
    if report_type == "Patient":
        q = db.session.query(Patient)
        if status:
            q = q.filter(Patient.status == status)
        data = [p.to_dict(exclude=["user_id"]) for p in q.all()]
        if data:
            df = pd.DataFrame(data)
            headers = ["ID", "Patient Code", "First Name", "Last Name", "DOB", "Gender", "Phone", "Email", "Blood Group", "Status"]
            # Reorder columns
            cols = ["id", "patient_code", "first_name", "last_name", "dob", "gender", "phone", "email", "blood_group", "status"]
            df = df.reindex(columns=cols)
            
    elif report_type == "Doctor":
        q = db.session.query(Doctor).join(Department)
        if status:
            q = q.filter(Doctor.status == status)
        if dept_id:
            q = q.filter(Doctor.department_id == int(dept_id))
        data = []
        for d in q.all():
            data.append({
                "id": d.id,
                "name": d.name,
                "email": d.email,
                "phone": d.phone,
                "specialization": d.specialization,
                "department": d.department.name,
                "license_reference": d.license_reference,
                "status": d.status
            })
        if data:
            df = pd.DataFrame(data)
            headers = ["ID", "Name", "Email", "Phone", "Specialization", "Department", "License Ref", "Status"]
            
    elif report_type == "Appointment":
        q = db.session.query(Appointment).join(Patient).join(Doctor).join(Department)
        if status:
            q = q.filter(Appointment.status == status)
        if doctor_id:
            q = q.filter(Appointment.doctor_id == int(doctor_id))
        if patient_id:
            q = q.filter(Appointment.patient_id == int(patient_id))
        if dept_id:
            q = q.filter(Appointment.department_id == int(dept_id))
        if date_from:
            df_parsed = parse_date(date_from)
            if df_parsed:
                q = q.filter(Appointment.appointment_date >= df_parsed)
        if date_to:
            dt_parsed = parse_date(date_to)
            if dt_parsed:
                q = q.filter(Appointment.appointment_date <= dt_parsed)
                
        data = []
        for a in q.all():
            data.append({
                "id": a.id,
                "patient": a.patient.full_name,
                "patient_code": a.patient.patient_code,
                "doctor": a.doctor.name,
                "department": a.department.name,
                "date": a.appointment_date.isoformat(),
                "time": a.time_slot,
                "status": a.status,
                "reason": a.reason
            })
        if data:
            df = pd.DataFrame(data)
            headers = ["ID", "Patient Name", "Patient Code", "Doctor Name", "Department", "Appointment Date", "Time Slot", "Status", "Reason"]
            
    elif report_type == "Vital":
        q = db.session.query(VitalRecord).join(Patient)
        if patient_id:
            q = q.filter(VitalRecord.patient_id == int(patient_id))
        if status:
            q = q.filter(VitalRecord.status == status)
        if date_from:
            df_parsed = parse_date(date_from)
            if df_parsed:
                q = q.filter(VitalRecord.recorded_date >= df_parsed)
        if date_to:
            dt_parsed = parse_date(date_to)
            if dt_parsed:
                q = q.filter(VitalRecord.recorded_date <= dt_parsed)
                
        data = []
        for v in q.all():
            data.append({
                "id": v.id,
                "patient": v.patient.full_name,
                "patient_code": v.patient.patient_code,
                "measurement": v.measurement_type,
                "value": v.value,
                "unit": v.unit,
                "date": v.recorded_date.isoformat(),
                "status": v.status
            })
        if data:
            df = pd.DataFrame(data)
            headers = ["ID", "Patient Name", "Patient Code", "Measurement Type", "Value", "Unit", "Recorded Date", "Status"]
            
    elif report_type == "Prescription":
        q = db.session.query(Prescription).join(Patient).join(Doctor)
        if status:
            q = q.filter(Prescription.status == status)
        if doctor_id:
            q = q.filter(Prescription.doctor_id == int(doctor_id))
        if patient_id:
            q = q.filter(Prescription.patient_id == int(patient_id))
            
        data = []
        for p in q.all():
            items_str = ", ".join([f"{item.medicine.name} ({item.dosage})" for item in p.items])
            data.append({
                "id": p.id,
                "patient": p.patient.full_name,
                "patient_code": p.patient.patient_code,
                "doctor": p.doctor.name,
                "date_prescribed": p.date_prescribed.isoformat(),
                "medications": items_str,
                "status": p.status
            })
        if data:
            df = pd.DataFrame(data)
            headers = ["ID", "Patient Name", "Patient Code", "Doctor Name", "Date Prescribed", "Medications List", "Status"]
            
    elif report_type == "Pipeline":
        q = db.session.query(PipelineRun).join(PipelineRun.pipeline)
        if status:
            q = q.filter(PipelineRun.status == status)
            
        data = []
        for run in q.all():
            data.append({
                "id": run.id,
                "pipeline": run.pipeline.name,
                "type": run.pipeline.pipeline_type,
                "start": run.start_time.isoformat(),
                "end": run.end_time.isoformat() if run.end_time else "",
                "status": run.status,
                "records": run.records_processed,
                "accepted": run.records_accepted,
                "rejected": run.records_rejected
            })
        if data:
            df = pd.DataFrame(data)
            headers = ["Run ID", "Pipeline Name", "Data Type", "Start Time", "End Time", "Execution Status", "Processed", "Accepted", "Rejected"]
            
    # Convert DataFrame to records list for template rendering
    if df is not None:
        results = df.to_dict(orient="records")
        
        # 3. IF EXPORT IS REQUESTED, RETURN AS DOWNLOADABLE STREAM
        if export_format in ["csv", "json"]:
            if export_format == "csv":
                csv_data = df.to_csv(index=False)
                return Response(
                    csv_data,
                    mimetype="text/csv",
                    headers={"Content-disposition": f"attachment; filename=report_{report_type.lower()}_{date.today().strftime('%Y%m%d')}.csv"}
                )
            else:
                json_data = df.to_json(orient="records", date_format="iso")
                return Response(
                    json_data,
                    mimetype="application/json",
                    headers={"Content-disposition": f"attachment; filename=report_{report_type.lower()}_{date.today().strftime('%Y%m%d')}.json"}
                )
                
    return render_template(
        "reports/index.html",
        results=results,
        headers=headers,
        report_type=report_type,
        date_from=date_from,
        date_to=date_to,
        status=status,
        doctor_id=doctor_id,
        patient_id=patient_id,
        department_id=dept_id,
        doctors=doctors,
        patients=patients,
        departments=departments
    )
