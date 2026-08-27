from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.settings_service import SettingsService
from app.utils.decorators import login_required
import logging

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")
settings_service = SettingsService()

@settings_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Renders and handles updates to user and system settings."""
    user_id = session.get("user_id")
    user_role = session.get("user_role")
    
    if request.method == "POST":
        pagination = request.form.get("pagination_per_page")
        notifications = request.form.get("enable_notifications")
        theme = request.form.get("theme")
        timezone = request.form.get("timezone")
        
        # Assemble preferences dict
        pref = {
            "pagination_per_page": pagination,
            "enable_notifications": notifications is not None,
            "theme": theme,
            "timezone": timezone
        }
        
        # Admin specific retention settings
        if user_role == "Administrator":
            retention = request.form.get("backup_retention_days")
            if retention:
                pref["backup_retention_days"] = retention
                
        settings_service.update_user_settings(pref, user_id)
        flash("Settings updated successfully.", "success")
        return redirect(url_for("settings.index"))
        
    user_settings = settings_service.get_user_settings()
    system_settings = settings_service.get_system_settings() if user_role == "Administrator" else {}
    
    return render_template(
        "settings/index.html",
        user_settings=user_settings,
        system_settings=system_settings
    )
