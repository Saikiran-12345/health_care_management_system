import json
import os
from flask import session, current_app
from app.services.base import BaseService
from app.models.audit import AuditLog

class SettingsService(BaseService):
    """SettingsService managing user-specific and application-wide preferences."""
    
    DEFAULT_SETTINGS = {
        "pagination_per_page": 20,
        "enable_notifications": True,
        "date_format": "%Y-%m-%d",
        "timezone": "UTC",
        "theme": "light",
        "backup_retention_days": 90
    }

    def get_user_settings(self):
        """Loads and returns settings from user session, falling back to defaults."""
        user_settings = session.get("user_settings")
        if not user_settings:
            user_settings = self.DEFAULT_SETTINGS.copy()
            session["user_settings"] = user_settings
        return user_settings

    def update_user_settings(self, settings_dict, user_id=None, ip_address=None, user_agent=None):
        """Updates and stores user preferences in their session."""
        current_settings = self.get_user_settings()
        
        # Merge changes
        for key, val in settings_dict.items():
            if key in self.DEFAULT_SETTINGS:
                # Type conversions
                if key == "pagination_per_page":
                    try:
                        current_settings[key] = max(5, min(100, int(val)))
                    except ValueError:
                        pass
                elif key == "enable_notifications":
                    current_settings[key] = str(val).lower() == "true" or val is True
                elif key == "backup_retention_days":
                    try:
                        current_settings[key] = max(1, int(val))
                    except ValueError:
                        pass
                else:
                    current_settings[key] = str(val).strip()
                    
        session["user_settings"] = current_settings
        
        # Log action
        log = AuditLog(
            user_id=user_id,
            action="SETTINGS",
            module="Settings",
            description="User updated preference settings."
        )
        self.add(log)
        self.commit()
        
        return current_settings
        
    def get_system_settings(self):
        """Returns standard system-wide settings, reading config limits."""
        return {
            "app_name": current_app.config.get("APP_NAME", "CareFlow"),
            "backup_dir": current_app.config.get("BACKUP_DIR"),
            "upload_dir": current_app.config.get("UPLOAD_DIR"),
            "max_upload_mb": current_app.config.get("MAX_CONTENT_LENGTH") / (1024 * 1024)
        }
