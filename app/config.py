import os
import logging
from pathlib import Path

# Base Directory path
BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    """Base Configuration class with shared default settings."""
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-change-this-in-production-1234567890")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Paths
    BACKUP_DIR = os.path.abspath(os.getenv("BACKUP_DIR", os.path.join(BASE_DIR, "backups")))
    UPLOAD_DIR = os.path.abspath(os.getenv("UPLOAD_DIR", os.path.join(BASE_DIR, "uploads")))
    
    # Application limits/pagination
    ITEMS_PER_PAGE = int(os.getenv("PAGINATION_PER_PAGE", 20))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size
    
    # Audit log settings
    AUDIT_LOG_RETENTION_DAYS = 90
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE = os.path.join(BASE_DIR, "careflow.log")

    @classmethod
    def get_database_url(cls):
        """Retrieves and normalizes the Database URL, falling back to SQLite if PostgreSQL is not active."""
        db_url = os.getenv("DATABASE_URL")
        if not db_url or "sqlite:///instance/" in db_url:
            # Fallback to local sqlite database in the project instance folder
            instance_dir = os.path.join(BASE_DIR, "instance")
            os.makedirs(instance_dir, exist_ok=True)
            db_path = os.path.join(instance_dir, "careflow.db")
            db_url = f"sqlite:///{db_path.replace('\\', '/')}"
        
        # Support postgres:// urls from older specs which need to be postgresql:// for SQLAlchemy
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql://", 1)
        return db_url


class DevelopmentConfig(Config):
    """Configuration for local development environment."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = Config.get_database_url()


class TestingConfig(Config):
    """Configuration for testing suites."""
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False
    # Use in-memory SQLite for testing to make it ultra-fast and isolated
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")


class ProductionConfig(Config):
    """Configuration for production-like local environment."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = Config.get_database_url()
    
    # More strict security configurations
    SESSION_COOKIE_SECURE = False  # Set to True if running HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


# Mapping configurations to string keys
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}

def setup_app_logging(app):
    """Configures structured logging for the application."""
    log_level = getattr(logging, app.config["LOG_LEVEL"], logging.INFO)
    
    # Configure root logger to output to both console and a log file
    logging.basicConfig(level=log_level, format=app.config["LOG_FORMAT"])
    
    # Create file handler
    try:
        os.makedirs(os.path.dirname(app.config["LOG_FILE"]), exist_ok=True)
        file_handler = logging.FileHandler(app.config["LOG_FILE"])
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter(app.config["LOG_FORMAT"]))
        app.logger.addHandler(file_handler)
    except Exception as e:
        app.logger.warning(f"Could not initialize log file: {e}")
        
    app.logger.info("Structured application logging initiated.")
