from flask import Blueprint, render_template, session, redirect, url_for
from app.utils.decorators import login_required
from app import db
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.models.health_record import HealthRecord
from app.models.prescription import Prescription
from app.models.pipeline import PipelineRun
from datetime import date
import pandas as pd
import numpy as np

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Renders the CareFlow management dashboard with KPI summary stats."""
    try:
        # Core counts
        total_patients = db.session.query(Patient).count()
        total_doctors = db.session.query(Doctor).count()
        
        today = date.today()
        today_appts = db.session.query(Appointment).filter(Appointment.appointment_date == today).count()
        
        pending_appts = db.session.query(Appointment).filter(
            Appointment.status.in_(["Scheduled", "Confirmed"])
        ).count()
        
        completed_appts = db.session.query(Appointment).filter(
            Appointment.status == "Completed"
        ).count()
        
        total_health_records = db.session.query(HealthRecord).count()
        
        active_prescriptions = db.session.query(Prescription).filter(
            Prescription.status == "Active"
        ).count()
        
        # Pipeline metrics
        total_runs = db.session.query(PipelineRun).count()
        success_runs = db.session.query(PipelineRun).filter_by(status="Completed").count()
        failed_runs = db.session.query(PipelineRun).filter_by(status="Failed").count()
        
        # Calculate overall success rate using Pandas/NumPy if runs exist
        pipeline_success_rate = 0.0
        if total_runs > 0:
            pipeline_success_rate = round((success_runs / total_runs) * 100, 1)
            
        # Calculate Average Data Quality Score across runs
        dq_scores = db.session.query(PipelineRun.logs).filter(
            PipelineRun.status == "Completed",
            PipelineRun.logs.like("%Data Quality Score%")
        ).all()
        
        avg_dq_score = 100.0
        if dq_scores:
            scores_list = []
            for log_tuple in dq_scores:
                log_text = log_tuple[0] or ""
                # Parse out quality score text line
                for line in log_text.split("\n"):
                    if "Data Quality Score computed:" in line:
                        try:
                            # Extract score e.g. "Data Quality Score computed: 92.5/100"
                            parts = line.split("computed:")
                            score = float(parts[1].split("/")[0].strip())
                            scores_list.append(score)
                        except Exception:
                            pass
            if scores_list:
                # Use numpy to compute average data quality score
                avg_dq_score = round(float(np.mean(scores_list)), 1)
                
        # Recent Appointments (limit 5)
        recent_appointments = db.session.query(Appointment).order_by(
            Appointment.appointment_date.desc(),
            Appointment.time_slot.desc()
        ).limit(5).all()
        
        # Recent Pipeline Runs (limit 5)
        recent_runs = db.session.query(PipelineRun).order_by(
            PipelineRun.start_time.desc()
        ).limit(5).all()
        
        return render_template(
            "dashboard/index.html",
            total_patients=total_patients,
            total_doctors=total_doctors,
            today_appts=today_appts,
            pending_appts=pending_appts,
            completed_appts=completed_appts,
            total_health_records=total_health_records,
            active_prescriptions=active_prescriptions,
            total_runs=total_runs,
            success_runs=success_runs,
            failed_runs=failed_runs,
            pipeline_success_rate=pipeline_success_rate,
            avg_dq_score=avg_dq_score,
            recent_appointments=recent_appointments,
            recent_runs=recent_runs
        )
    except Exception as e:
        current_app_logger().error(f"Error loading dashboard stats: {e}")
        # Return fallback dashboard template in case of initialization errors
        return render_template(
            "dashboard/index.html",
            total_patients=0, total_doctors=0, today_appts=0, pending_appts=0,
            completed_appts=0, total_health_records=0, active_prescriptions=0,
            total_runs=0, success_runs=0, failed_runs=0, pipeline_success_rate=0.0,
            avg_dq_score=100.0, recent_appointments=[], recent_runs=[]
        )

def current_app_logger():
    import logging
    return logging.getLogger("DashboardView")
