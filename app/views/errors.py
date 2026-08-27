from flask import Blueprint, render_template, request, current_app
import logging

errors_bp = Blueprint("errors", __name__)
logger = logging.getLogger("ErrorHandler")

@errors_bp.app_errorhandler(400)
def bad_request(error):
    """Handles 400 Bad Request errors."""
    logger.warning(f"400 Bad Request: {request.url} - {error}")
    return render_template("errors/400.html", error=error), 400


@errors_bp.app_errorhandler(401)
def unauthorized(error):
    """Handles 401 Unauthorized errors."""
    logger.warning(f"401 Unauthorized access: {request.url}")
    return render_template("errors/401.html", error=error), 401


@errors_bp.app_errorhandler(403)
def forbidden(error):
    """Handles 403 Forbidden errors."""
    logger.warning(f"403 Forbidden: {request.url} - Role checking fail.")
    return render_template("errors/403.html", error=error), 403


@errors_bp.app_errorhandler(404)
def not_found(error):
    """Handles 404 Not Found errors."""
    logger.info(f"404 Not Found: {request.url}")
    return render_template("errors/404.html", error=error), 404


@errors_bp.app_errorhandler(405)
def method_not_allowed(error):
    """Handles 405 Method Not Allowed errors."""
    logger.warning(f"405 Method Not Allowed: {request.url} - {request.method}")
    return render_template("errors/405.html", error=error), 405


@errors_bp.app_errorhandler(409)
def conflict(error):
    """Handles 409 Conflict database errors."""
    logger.error(f"409 Database Conflict: {request.url} - {error}")
    return render_template("errors/409.html", error=error), 409


@errors_bp.app_errorhandler(422)
def unprocessable_entity(error):
    """Handles 422 Unprocessable Entity request validations."""
    logger.warning(f"422 Unprocessable Entity: {request.url} - {error}")
    return render_template("errors/422.html", error=error), 422


@errors_bp.app_errorhandler(500)
def internal_server_error(error):
    """Handles 500 Internal Server Error crashes, printing trace logs internally."""
    logger.error(f"500 Internal Server Error: {request.url}", exc_info=True)
    return render_template("errors/500.html", error=error), 500
