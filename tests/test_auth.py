import pytest
from app.models.user import User
from app.services.auth_service import AuthService

def test_user_password_hashing(app, db):
    """Verifies that User password hashing and verification work properly."""
    u = User(name="Charlie", email="charlie@test.com", password="SecurePassword123")
    assert u.password_hash != "SecurePassword123"
    assert u.check_password("SecurePassword123") is True
    assert u.check_password("IncorrectPassword") is False

def test_auth_service_authenticate(app, db, seed_test_data):
    """Tests the AuthService authenticate method, including failed log tracking."""
    service = AuthService()
    
    # Success Login
    user, err = service.authenticate_user("admin@test.com", "Password123")
    assert err is None
    assert user.name == "Test Admin"
    assert user.failed_login_attempts == 0
    
    # Failed Password
    user, err = service.authenticate_user("admin@test.com", "WrongPassword")
    assert user is None
    assert "Invalid email or password" in err
    
    # Verify counter incremented
    admin_user = db.session.query(User).filter_by(email="admin@test.com").first()
    assert admin_user.failed_login_attempts == 1

def test_login_routes(client, seed_test_data):
    """Tests routes login/logout view flow."""
    # GET Login page
    res = client.get("/auth/login")
    assert res.status_code == 200
    assert b"Login" in res.data
    
    # POST Login Success
    res = client.post("/auth/login", data={
        "email": "admin@test.com",
        "password": "Password123"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome back, Test Admin!" in res.data
    
    # GET Profile
    res = client.get("/auth/profile")
    assert res.status_code == 200
    assert b"Test Admin" in res.data
    
    # GET Logout
    res = client.get("/auth/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"logged out successfully" in res.data
