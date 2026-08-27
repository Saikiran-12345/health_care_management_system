from app.services.base import BaseService
from app.models.queue import QueueEntry
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.audit import AuditLog
from datetime import datetime
import pandas as pd

class QueueService(BaseService):
    """QueueService managing clinic check-in queue and waiting room wait times."""

    def get_active_queue(self):
        """Returns all patients currently in the waiting room or consultation rooms."""
        return self.session.query(QueueEntry).filter(
            QueueEntry.status.in_(["Waiting", "Triage", "In Consultation"])
        ).order_by(QueueEntry.arrival_time.asc()).all()

    def get_queue_by_id(self, entry_id):
        """Returns a queue entry by primary key ID."""
        return self.session.query(QueueEntry).filter_by(id=entry_id).first()

    def check_in_patient(self, patient_id, appointment_id=None, triage_priority="Normal", notes=None, user_id=None):
        """Registers a patient arrival and checks them into the clinic queue."""
        # Verify patient exists
        pat = self.session.query(Patient).filter_by(id=patient_id).first()
        if not pat:
            return None, "Patient chart not found."
            
        # Prevent double check-in
        active = self.session.query(QueueEntry).filter(
            QueueEntry.patient_id == patient_id,
            QueueEntry.status.in_(["Waiting", "Triage", "In Consultation"])
        ).first()
        if active:
            return None, "Patient is already checked in and in queue."

        if triage_priority not in ["Normal", "Urgent", "Emergent"]:
            return None, "Invalid triage priority level classification."

        entry = QueueEntry(
            patient_id=patient_id,
            appointment_id=appointment_id,
            triage_priority=triage_priority,
            status="Waiting",
            notes=notes
        )
        self.add(entry)
        self.commit()

        # Update appointment status if checking in for a booked slot
        if appointment_id:
            appt = self.session.query(Appointment).filter_by(id=appointment_id).first()
            if appt:
                appt.status = "Confirmed"
                self.commit()

        # Audit
        log = AuditLog(
            user_id=user_id,
            action="CREATE",
            module="Queue",
            record_id=entry.id,
            description=f"Checked in patient {pat.patient_code} to queue. Priority: {triage_priority}"
        )
        self.add(log)
        self.commit()

        return entry, None

    def start_consultation(self, entry_id, user_id=None):
        """Moves a patient into the consulting room."""
        entry = self.get_queue_by_id(entry_id)
        if not entry:
            return None, "Queue entry not found."
            
        entry.start_consultation()
        self.commit()

        # Update linked appointment if exists
        if entry.appointment_id:
            appt = self.session.query(Appointment).filter_by(id=entry.appointment_id).first()
            if appt:
                appt.status = "Confirmed"
                self.commit()

        log = AuditLog(
            user_id=user_id,
            action="UPDATE",
            module="Queue",
            record_id=entry_id,
            description=f"Started consultation for patient ID {entry.patient_id}"
        )
        self.add(log)
        self.commit()
        return entry, None

    def discharge_patient(self, entry_id, user_id=None):
        """Discharges a patient after their consult is complete."""
        entry = self.get_queue_by_id(entry_id)
        if not entry:
            return None, "Queue entry not found."
            
        entry.discharge()
        self.commit()

        # If there is a linked appointment, mark it completed
        if entry.appointment_id:
            appt = self.session.query(Appointment).filter_by(id=entry.appointment_id).first()
            if appt:
                appt.status = "Completed"
                self.commit()

        log = AuditLog(
            user_id=user_id,
            action="UPDATE",
            module="Queue",
            record_id=entry_id,
            description=f"Discharged patient ID {entry.patient_id} from queue"
        )
        self.add(log)
        self.commit()
        return entry, None

    def calculate_average_wait_times(self):
        """Uses Pandas to calculate the rolling average wait time in minutes for discharged patients."""
        # Query discharged/consulting entries from the last 7 days
        entries = self.session.query(QueueEntry).filter(
            QueueEntry.consultation_start_time.isnot(None)
        ).all()
        
        if not entries:
            return {
                "overall_avg_minutes": 0.0,
                "urgent_avg_minutes": 0.0,
                "normal_avg_minutes": 0.0,
                "total_processed": 0
            }

        # Convert to Pandas DataFrame
        data = []
        for e in entries:
            data.append({
                "triage_priority": e.triage_priority,
                "arrival_time": e.arrival_time,
                "consultation_start_time": e.consultation_start_time
            })
            
        df = pd.DataFrame(data)
        
        # Calculate diff in minutes
        df["wait_time_minutes"] = (df["consultation_start_time"] - df["arrival_time"]).dt.total_seconds() / 60.0
        
        # Clip negative calculations just in case
        df["wait_time_minutes"] = df["wait_time_minutes"].clip(lower=0.0)
        
        overall_avg = float(df["wait_time_minutes"].mean())
        
        # Group by priority
        grouped = df.groupby("triage_priority")["wait_time_minutes"].mean()
        
        return {
            "overall_avg_minutes": round(overall_avg, 1),
            "urgent_avg_minutes": round(float(grouped.get("Urgent", 0.0)), 1),
            "normal_avg_minutes": round(float(grouped.get("Normal", 0.0)), 1),
            "total_processed": len(df)
        }
