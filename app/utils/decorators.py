from functools import wraps
from flask import session, redirect, url_for, flash, abort

def login_required(f):
    """Enforces that a user is logged in via their session."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to access this page.", "error")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    """Enforces that the logged-in user possesses one of the specified roles.
    
    Roles: Administrator, Doctor, Receptionist, Patient
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session:
                flash("Please login to access this page.", "error")
                return redirect(url_for("auth.login"))
            
            user_role = session.get("user_role")
            if user_role not in roles:
                # If they are not authorized, abort with 403 Forbidden
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
