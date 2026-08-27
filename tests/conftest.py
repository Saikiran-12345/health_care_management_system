import os
import sys
import pytest
from datetime import date

# Adjust python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app, db as _db
from app.models.user import User
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.department import Department

@pytest.fixture(scope="session")
def app():
    """Session-wide test Flask application."""
    app = create_app("testing")
    return app

@pytest.fixture(scope="function")
def db(app):
    """Function-isolated database tables."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.remove()
        _db.drop_all()

@pytest.fixture(scope="function")
def client(app, db):
    """Isolated test client instance."""
    return app.test_client()

@pytest.fixture(scope="function")
def seed_test_data(db):
    """Seeds standard operational lookup data for testing views/services."""
    # Seed Department
    dept = Department(name="General Medicine", code="GEN", description="General care services")
    db.session.add(dept)
    db.session.flush()
    
    # Seed Admin User
    admin = User(name="Test Admin", email="admin@test.com", password="Password123", role="Administrator")
    db.session.add(admin)
    
    # Seed Doctor User & Profile
    doc_user = User(name="Dr. Tester", email="doctor@test.com", password="Password123", role="Doctor")
    db.session.add(doc_user)
    db.session.flush()
    
    doc = Doctor(
        name="Dr. Tester",
        email="doctor@test.com",
        phone="+998877",
        specialization="Family Medicine",
        department_id=dept.id,
        license_reference="LIC-TEST",
        user_id=doc_user.id
    )
    db.session.add(doc)
    
    # Seed Patient
    pat = Patient(
        first_name="John",
        last_name="Test",
        dob=date(1990, 5, 10),
        gender="Male",
        phone="+123456",
        email="john@test.com"
    )
    pat.patient_code = "P-10001"
    db.session.add(pat)
    
    db.session.commit()
    return {
        "department": dept,
        "admin": admin,
        "doctor": doc,
        "patient": pat
    }
