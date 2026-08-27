from datetime import datetime, date
from app.services.base import BaseService
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.audit import AuditLog
from app.models.notification import Notification
from app.models.reminder import Reminder
from app.utils.helpers import parse_date, normalize_text
from sqlalchemy import and_, or_

class AppointmentService(BaseService):
    """AppointmentService managing doctor visit scheduling and scheduling conflicts."""
    
    def check_scheduling_conflict(self, doctor_id, appointment_date, time_slot, exclude_appointment_id=None):
        """Checks if a doctor is already booked for a specific date and time slot.
        
        Excludes cancelled appointments and optionally a specific ID (useful for rescheduling).
        """
        appt_date_parsed = parse_date(appointment_date)
        if not appt_date_parsed:
            return True, "Invalid appointment date."
            
        query = self.session.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appt_date_parsed,
            Appointment.time_slot == time_slot.strip(),
            Appointment.status.in_(["Scheduled", "Confirmed"])
        )
        
        if exclude_appointment_id:
            query = query.filter(Appointment.id != exclude_appointment_id)
            
        conflicting = query.first()
        if conflicting:
            return True, f"Dr. {conflicting.doctor.name} is already booked at {time_slot} on {appt_date_parsed.strftime('%Y-%m-%d')}."
            
        return False, None

    def create_appointment(self, patient_id, doctor_id, department_id, appointment_date, time_slot, reason,
                           notes=None, ip_address=None, user_agent=None):
        """Schedules a new appointment, preventing overlaps and spawning reminders."""
        reason = normalize_text(reason)
        if not reason:
            return None, "Reason for appointment is required."
            
        # Verify patient and doctor exist
        patient = self.session.get(Patient, patient_id)
        if not patient or patient.status != "Active":
            return None, "Active Patient profile not found."
            
        doctor = self.session.get(Doctor, doctor_id)
        if not doctor or doctor.status != "Active":
            return None, "Active Doctor profile not found."
            
        # Validate date
        date_parsed = parse_date(appointment_date)
        if not date_parsed:
            return None, "Invalid date format."
            
        if date_parsed < date.today():
            return None, "Cannot schedule appointments in the past."
            
        # Check conflicts
        has_conflict, conflict_msg = self.check_scheduling_conflict(doctor_id, date_parsed, time_slot)
        if has_conflict:
            return None, conflict_msg
            
        try:
            appointment = Appointment(
                patient_id=patient_id,
                doctor_id=doctor_id,
                department_id=department_id,
                appointment_date=date_parsed,
                time_slot=time_slot.strip(),
                reason=reason,
                status="Scheduled",
                notes=notes
            )
            self.add(appointment)
            self.commit() # Commit to get ID
            
            # Send Notification to Doctor if linked to a User
            if doctor.user_id:
                notif = Notification(
                    user_id=doctor.user_id,
                    title="New Appointment Scheduled",
                    message=f"Appointment scheduled with {patient.full_name} on {date_parsed} at {time_slot}.",
                    notification_type="Info",
                    link=f"/appointments/"
                )
                self.add(notif)
                
            # Send Notification to Patient if linked to a User
            if patient.user_id:
                notif = Notification(
                    user_id=patient.user_id,
                    title="Appointment Scheduled",
                    message=f"Your appointment with Dr. {doctor.name} is scheduled on {date_parsed} at {time_slot}.",
                    notification_type="Info",
                    link=f"/appointments/"
                )
                self.add(notif)
                
            # Create Reminder for the Patient
            reminder_time = datetime.combine(date_parsed, datetime.min.time()) # trigger morning of appointment
            reminder = Reminder(
                patient_id=patient.id,
                title=f"Appointment with Dr. {doctor.name}",
                trigger_time=reminder_time,
                description=f"Reason: {reason}. Time: {time_slot}.",
                reminder_type="Appointment"
            )
            self.add(reminder)
            
            # Audit log
            log = AuditLog(
                user_id=session_user_id() or patient.user_id,
                action="CREATE",
                module="Appointments",
                record_id=appointment.id,
                description=f"Scheduled appointment {appointment.id} for {patient.full_name} with Dr. {doctor.name}",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return appointment, None
            
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error creating appointment: {str(e)}")
            return None, "An error occurred while scheduling the appointment."

    def reschedule_appointment(self, appointment_id, appointment_date, time_slot, ip_address=None, user_agent=None):
        """Reschedules an appointment, checking conflict and logging rescheduled status."""
        appointment = self.session.get(Appointment, appointment_id)
        if not appointment:
            return None, "Appointment not found."
            
        if appointment.status in ["Completed", "Cancelled"]:
            return None, f"Cannot reschedule an appointment that is already {appointment.status.lower()}."
            
        date_parsed = parse_date(appointment_date)
        if not date_parsed:
            return None, "Invalid date format."
            
        if date_parsed < date.today():
            return None, "Cannot reschedule appointments to past dates."
            
        # Check conflicts
        has_conflict, conflict_msg = self.check_scheduling_conflict(
            appointment.doctor_id, date_parsed, time_slot, exclude_appointment_id=appointment_id
        )
        if has_conflict:
            return None, conflict_msg
            
        try:
            old_date = appointment.appointment_date
            old_time = appointment.time_slot
            
            appointment.reschedule(date_parsed, time_slot)
            
            # Update Reminder trigger time
            reminder = self.session.query(Reminder).filter_by(
                patient_id=appointment.patient_id,
                title=f"Appointment with Dr. {appointment.doctor.name}",
                status="Pending"
            ).first()
            if reminder:
                reminder.trigger_time = datetime.combine(date_parsed, datetime.min.time())
                reminder.description = f"Reason: {appointment.reason}. Time: {time_slot}. Rescheduled."
                self.add(reminder)
                
            # Log Notifications
            if appointment.doctor.user_id:
                notif = Notification(
                    user_id=appointment.doctor.user_id,
                    title="Appointment Rescheduled",
                    message=f"Appointment with {appointment.patient.full_name} rescheduled from {old_date} {old_time} to {date_parsed} {time_slot}.",
                    notification_type="Warning"
                )
                self.add(notif)
                
            log = AuditLog(
                user_id=session_user_id(),
                action="RESCHEDULE",
                module="Appointments",
                record_id=appointment.id,
                description=f"Rescheduled appointment {appointment.id} from {old_date} {old_time} to {date_parsed} {time_slot}.",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            
            return appointment, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error rescheduling appointment: {str(e)}")
            return None, "An error occurred during rescheduling."

    def update_status(self, appointment_id, status, notes=None, ip_address=None, user_agent=None):
        """Updates appointment status and logs audits (e.g. Scheduled -> Confirmed -> Completed)."""
        appointment = self.session.get(Appointment, appointment_id)
        if not appointment:
            return False, "Appointment not found."
            
        valid_statuses = ["Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"]
        if status not in valid_statuses:
            return False, "Invalid status type."
            
        try:
            old_status = appointment.status
            appointment.status = status
            if notes:
                appointment.notes = f"{appointment.notes or ''}\n[{datetime.utcnow().strftime('%Y-%m-%d')}] Status changed to {status}: {notes}".strip()
                
            appointment.updated_at = datetime.utcnow()
            self.add(appointment)
            
            # Send Notification if completed or cancelled
            if status == "Cancelled" and appointment.doctor.user_id:
                notif = Notification(
                    user_id=appointment.doctor.user_id,
                    title="Appointment Cancelled",
                    message=f"Appointment scheduled for {appointment.appointment_date} with {appointment.patient.full_name} was cancelled.",
                    notification_type="Warning"
                )
                self.add(notif)
                
            log = AuditLog(
                user_id=session_user_id(),
                action="UPDATE_STATUS",
                module="Appointments",
                record_id=appointment.id,
                description=f"Changed appointment {appointment.id} status from {old_status} to {status}.",
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.add(log)
            self.commit()
            return True, None
        except Exception as e:
            self.rollback()
            self.logger.error(f"Error updating appointment status: {e}")
            return False, "An error occurred."

    def search_appointments_paginated(self, query=None, patient_id=None, doctor_id=None, department_id=None,
                                      status=None, date_from=None, date_to=None, page=1, per_page=20):
        """Searches and filters appointments with multi-criteria conditions."""
        q = self.session.query(Appointment).join(Patient).join(Doctor)
        
        if patient_id:
            q = q.filter(Appointment.patient_id == int(patient_id))
        if doctor_id:
            q = q.filter(Appointment.doctor_id == int(doctor_id))
        if department_id:
            q = q.filter(Appointment.department_id == int(department_id))
        if status:
            q = q.filter(Appointment.status == status)
            
        if date_from:
            date_from_parsed = parse_date(date_from)
            if date_from_parsed:
                q = q.filter(Appointment.appointment_date >= date_from_parsed)
        if date_to:
            date_to_parsed = parse_date(date_to)
            if date_to_parsed:
                q = q.filter(Appointment.appointment_date <= date_to_parsed)
                
        if query:
            clean_q = f"%{query.strip()}%"
            q = q.filter(or_(
                Patient.first_name.ilike(clean_q),
                Patient.last_name.ilike(clean_q),
                Patient.patient_code.ilike(clean_q),
                Doctor.name.ilike(clean_q),
                Appointment.reason.ilike(clean_q)
            ))
            
        return q.order_by(Appointment.appointment_date.desc(), Appointment.time_slot.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )


# Helper function to get current user ID from session
def session_user_id():
    try:
        from flask import session
        return session.get("user_id")
    except RuntimeError:
        return None
