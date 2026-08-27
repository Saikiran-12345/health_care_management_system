import os
from flask import Flask, render_template, request, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from app.config import config_by_name, setup_app_logging

# Initialize extensions
db = SQLAlchemy()

def create_app(config_name=None):
    """Application factory for CareFlow."""
    if not config_name:
        config_name = os.getenv("FLASK_ENV", "development")
        
    app = Flask(__name__, 
                template_folder="../templates", 
                static_folder="../static")
                
    # Load configuration
    config_obj = config_by_name.get(config_name, config_by_name["default"])
    app.config.from_object(config_obj)
    
    # Configure logging
    setup_app_logging(app)
    
    # Initialize database
    db.init_app(app)
    
    # Ensure folders exist
    os.makedirs(app.config["BACKUP_DIR"], exist_ok=True)
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    
    # Context processor to make general variables available to templates
    @app.context_processor
    def inject_global_vars():
        from app.models.notification import Notification
        from app.services.message_service import MessageService
        
        unread_count = 0
        unread_msgs = 0
        user_id = session.get("user_id")
        if user_id:
            try:
                unread_count = db.session.query(Notification).filter_by(
                    user_id=user_id, status="Unread"
                ).count()
                
                # Query unread messages
                msg_service = MessageService()
                unread_msgs = msg_service.get_unread_count(user_id)
            except Exception:
                pass
                
        return {
            "app_name": app.config.get("APP_NAME", "CareFlow"),
            "current_user_name": session.get("user_name"),
            "current_user_role": session.get("user_role"),
            "current_user_email": session.get("user_email"),
            "unread_notifications_count": unread_count,
            "unread_messages_count": unread_msgs
        }
        
    # Register views/blueprints
    from app.views.auth import auth_bp
    from app.views.dashboard import dashboard_bp
    from app.views.patients import patients_bp
    from app.views.doctors import doctors_bp
    from app.views.departments import departments_bp
    from app.views.appointments import appointments_bp
    from app.views.health_records import health_records_bp
    from app.views.vitals import vitals_bp
    from app.views.prescriptions import prescriptions_bp
    from app.views.medicines import medicines_bp
    from app.views.pipelines import pipelines_bp
    from app.views.reports import reports_bp
    from app.views.analytics import analytics_bp
    from app.views.settings import settings_bp
    from app.views.audit import audit_bp
    from app.views.errors import errors_bp
    from app.views.icd10 import icd10_bp
    from app.views.allergies import allergies_bp
    from app.views.immunizations import immunizations_bp
    from app.views.lab_orders import lab_orders_bp
    from app.views.queues import queues_bp
    from app.views.insurance import insurance_bp
    from app.views.messages import messages_bp
    from app.views.cardiology import cardiology_bp
    from app.views.endocrinology import endocrinology_bp
    from app.views.pediatrics import pediatrics_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(doctors_bp)
    app.register_blueprint(departments_bp)
    app.register_blueprint(appointments_bp)
    app.register_blueprint(health_records_bp)
    app.register_blueprint(vitals_bp)
    app.register_blueprint(prescriptions_bp)
    app.register_blueprint(medicines_bp)
    app.register_blueprint(pipelines_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(errors_bp)
    app.register_blueprint(icd10_bp)
    app.register_blueprint(allergies_bp)
    app.register_blueprint(immunizations_bp)
    app.register_blueprint(lab_orders_bp)
    app.register_blueprint(queues_bp)
    app.register_blueprint(insurance_bp)
    app.register_blueprint(messages_bp)
    app.register_blueprint(cardiology_bp)
    app.register_blueprint(endocrinology_bp)
    app.register_blueprint(pediatrics_bp)
    
    app.logger.info(f"CareFlow Application booted with config: {config_name}")
    return app
