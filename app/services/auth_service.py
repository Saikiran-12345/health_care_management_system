from datetime import datetime
from app.services.base import BaseService
from app.models.user import User
from app.models.audit import AuditLog
from sqlalchemy.exc import IntegrityError

class AuthService(BaseService):
    """AuthService managing authentication, registrations, and account lockouts."""
    
    def authenticate_user(self, email, password, ip_address=None, user_agent=None):
        """Verifies email/password, tracks logins, and logs events to Audit."""
        email_clean = email.lower().strip()
        user = self.session.query(User).filter_by(email=email_clean).first()
        
        if not user:
            # Audit anonymous log in attempt
            log = AuditLog(
                user_id=None,
                action="LOGIN_FAILED",
                module="Auth",
                description=f"Failed login attempt for non-existent email: {email_clean}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return None, "Invalid email or password."
            
        if user.status == "Blocked":
            log = AuditLog(
                user_id=user.id,
                action="LOGIN_BLOCKED",
                module="Auth",
                description=f"Attempted login on blocked account: {email_clean}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return None, "Account is blocked. Please contact an Administrator."
            
        if user.status == "Inactive":
            return None, "Account is inactive. Please contact an Administrator."
            
        # Verify password
        if not user.check_password(password):
            user.increment_failed_logins()
            log = AuditLog(
                user_id=user.id,
                action="LOGIN_FAILED",
                module="Auth",
                description=f"Incorrect password attempt for user: {email_clean}. Failed attempts: {user.failed_login_attempts}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            if user.status == "Blocked":
                return None, "Account locked due to too many failed attempts."
            return None, "Invalid email or password."
            
        # Success login
        user.reset_failed_logins()
        user.last_login = datetime.utcnow()
        self.add(user)
        
        log = AuditLog(
            user_id=user.id,
            action="LOGIN_SUCCESS",
            module="Auth",
            description=f"User {user.name} logged in successfully.",
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.add(log)
        self.commit()
        
        return user, None

    def register_user(self, name, email, password, role="Patient", status="Active", ip_address=None, user_agent=None):
        """Creates a new User record and logs the creation."""
        email_clean = email.lower().strip()
        
        # Check if email exists
        existing = self.session.query(User).filter_by(email=email_clean).first()
        if existing:
            return None, "Email is already registered."
            
        try:
            user = User(
                name=name.strip(),
                email=email_clean,
                password=password,
                role=role,
                status=status
            )
            self.add(user)
            self.commit()  # commit to get ID
            
            # Log registration in Audit log
            log = AuditLog(
                user_id=user.id,
                action="REGISTER",
                module="Auth",
                record_id=user.id,
                description=f"User registered name: {user.name}, email: {user.email}, role: {user.role}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return user, None
            
        except IntegrityError:
            self.rollback()
            return None, "Database integrity violation. User already exists."
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error registering user: {str(e)}")
            return None, "An error occurred during registration."

    def logout_user(self, user_id, ip_address=None, user_agent=None):
        """Logs out user and records action in audit."""
        user = self.session.get(User, user_id)
        if user:
            log = AuditLog(
                user_id=user.id,
                action="LOGOUT",
                module="Auth",
                description=f"User {user.name} logged out.",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
        return True
