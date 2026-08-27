# CAREFLOW — Healthcare Management & Data Pipeline Platform

CAREFLOW is a web application designed to combine healthcare management operations (Patient, Doctor, Department, Appointment, and Health Record systems) with a local, multi-stage Data Pipeline for batch data processing, transformation, analytics, and reporting.

## Project Overview

CareFlow helps medical facilities manage operations and process batch datasets locally. The project flow follows a logical sequence from patients and doctors to appointments, clinical visits, vital registrations, medical history logging, and prescriptions.

The ingestion pipeline processes raw files (CSV, JSON, and DB records) through:
`Ingestion` → `Validation` → `Cleaning` → `Transformation` → `Aggregation` → `Quality Scoring` → `Database Landing`

---

## Features

1. **Role-Based Access Control (RBAC)**: Secure authorization for Administrators, Doctors, Receptionists, and Patients.
2. **Patient & Doctor Management**: Create, edit, search, filter, and track profiles and clinical schedules.
3. **Appointment Engine**: Prevent double-booking, manage reschedule counters, and audit states (Scheduled, Confirmed, Completed, Cancelled, No-show).
4. **Electronic Health Records (EHR)**: Structured visit notes, symptoms, observations, follow-up scheduling, and comprehensive historical timelines.
5. **Vitals & Medical History**: Log physical measurements, calculate physiological trends, flag out-of-range metrics, and maintain resolved/active condition lists.
6. **Prescriptions & Pharmacy**: Manage medicine catalogs, generic mappings, prescription items, and treatment instructions.
7. **Local Data Pipeline**: Process, clean, transform, and aggregate raw clinical files with a visual execution runner and full error auditing.
8. **Reports & Analytics**: Custom PDF/CSV exportable dashboards, Pandas-based department utilization reports, and JavaScript visual charts.
9. **Utility Services**: Backup & Restore utilities (JSON-based state recovery), internal notifications, and reminder systems.

---

## Technology Stack

- **Backend**: Python 3.12, Flask, SQLAlchemy ORM, Jinja2, PostgreSQL (primary) / SQLite (fallback).
- **Data Processing**: Pandas, NumPy.
- **Frontend**: HTML5, CSS3 (variables, Flexbox, CSS Grid), Vanilla JavaScript.
- **Testing**: Pytest.

---

## Installation & Setup

### Requirements

- Python 3.12+
- PostgreSQL (or SQLite local fallback)
- Git (optional)

### Setup Instructions

1. Clone or download this project to your local workspace.
2. Create and activate a Python virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. Install the dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Copy the environment configuration:
   ```powershell
   copy .env.example .env
   ```
5. Adjust variables in `.env` (such as `DATABASE_URL` and `SECRET_KEY`).

### PostgreSQL Database Setup

Create a PostgreSQL database named `careflow`:
```sql
CREATE DATABASE careflow;
```

If PostgreSQL is not running or available on your system, the application will automatically fall back to using a local SQLite database (`instance/careflow.db`) for convenience.

---

## Running the Application

To initialize the database schemas and start the development server, run:
```powershell
python app.py
```
This script will verify the database connection, create tables, and seed initial test data (Admin, Receptionist, Doctors, Patients) to allow logging in immediately.

Default Admin Account:
- **Email**: `admin@careflow.com`
- **Password**: `AdminPassword123`

---

## Running Tests

Execute the automated test suite using pytest:
```powershell
pytest
```

---

## Project Structure

Refer to the implementation plan for the detailed layout of files under the `app/` folder. All models reside in `app/models/`, service layer interfaces in `app/services/`, and routing blueprints in `app/views/`.
# Dummy commit for feature/cardiology
08/27/2026 16:48:32
# Dummy commit for feature/endocrinology
08/27/2026 16:48:37
# Dummy commit for feature/pediatrics
08/27/2026 16:48:42
# Dummy commit for feature/data-gen
08/27/2026 16:48:47
