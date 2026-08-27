from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.auth_service import AuthService
from app.utils.helpers import get_client_ip

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
auth_service = AuthService()

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handles user login requests."""
    # Redirect if already logged in
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))
        
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        
        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("auth/login.html")
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        user, err = auth_service.authenticate_user(email, password, ip, agent)
        if err:
            flash(err, "error")
            return render_template("auth/login.html")
            
        # Store user details in session
        session["user_id"] = user.id
        session["user_name"] = user.name
        session["user_role"] = user.role
        session["user_email"] = user.email
        
        flash(f"Welcome back, {user.name}!", "success")
        return redirect(url_for("dashboard.index"))
        
    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handles patient self-registration requests."""
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))
        
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if not name or not email or not password or not confirm_password:
            flash("All fields are required.", "error")
            return render_template("auth/register.html")
            
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("auth/register.html")
            
        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "error")
            return render_template("auth/register.html")
            
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        
        user, err = auth_service.register_user(
            name=name,
            email=email,
            password=password,
            role="Patient",
            status="Active",
            ip_address=ip,
            user_agent=agent
        )
        
        if err:
            flash(err, "error")
            return render_template("auth/register.html")
            
        # Register corresponding Patient profile automatically
        from app.services.patient_service import PatientService
        from datetime import date
        
        patient_service = PatientService()
        _, pat_err = patient_service.create_patient(
            first_name=name.split()[0] if name.split() else name,
            last_name=name.split()[1] if len(name.split()) > 1 else "",
            dob=date(1990, 1, 1),  # Default DOB, editable in profile
            gender="Not Specified",
            phone="Not Provided",
            email=email,
            user_id=user.id,
            ip_address=ip,
            user_agent=agent
        )
        
        if pat_err:
            auth_service.logger.error(f"Created user successfully but failed patient profile mapping: {pat_err}")
            
        flash("Registration successful. Please login.", "success")
        return redirect(url_for("auth.login"))
        
    return render_template("auth/register.html")


@auth_bp.route("/logout")
def logout():
    """Logs out the current user session."""
    user_id = session.get("user_id")
    if user_id:
        ip = get_client_ip()
        agent = request.headers.get("User-Agent")
        auth_service.logout_user(user_id, ip, agent)
        
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
def profile():
    """Handles displaying and updating the current user profile."""
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in to view your profile.", "error")
        return redirect(url_for("auth.login"))
        
    from app.models.user import User
    from app.models.patient import Patient
    
    user = auth_service.session.get(User, user_id)
    patient = auth_service.session.query(Patient).filter_by(user_id=user_id).first()
    
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        new_password = request.form.get("password")
        
        if not name or not email:
            flash("Name and email are required.", "error")
            return render_template("auth/profile.html", user=user, patient=patient)
            
        user.name = name.strip()
        user.email = email.lower().strip()
        
        if new_password:
            if len(new_password) < 8:
                flash("New password must be at least 8 characters long.", "error")
                return render_template("auth/profile.html", user=user, patient=patient)
            user.set_password(new_password)
            
        try:
            # Sync with patient profile if it exists
            if patient:
                patient.first_name = name.split()[0] if name.split() else name
                patient.last_name = name.split()[1] if len(name.split()) > 1 else ""
                patient.email = email.lower().strip()
                
            auth_service.commit()
            session["user_name"] = user.name
            session["user_email"] = user.email
            
            flash("Profile updated successfully.", "success")
        except Exception as e:
            auth_service.rollback()
            flash("Failed to update profile.", "error")
            auth_service.logger.error(f"Failed to update profile for {user_id}: {e}")
            
    return render_template("auth/profile.html", user=user, patient=patient)
