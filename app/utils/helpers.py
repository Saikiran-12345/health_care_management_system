import re
from datetime import datetime, date
from flask import request

def get_client_ip():
    """Extracts the client's IP address from request, handling headers."""
    if not request:
        return "127.0.0.1"
    # Check for reverse proxy header
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Get the first IP in the list
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"

def parse_date(date_str, formats=None):
    """Safely parses dates from various string patterns."""
    if not date_str:
        return None
    if isinstance(date_str, (date, datetime)):
        return date_str
        
    if formats is None:
        formats = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"]
        
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None

def parse_datetime(dt_str, formats=None):
    """Safely parses datetimes from various string patterns."""
    if not dt_str:
        return None
    if isinstance(dt_str, datetime):
        return dt_str
    if isinstance(dt_str, date):
        return datetime(dt_str.year, dt_str.month, dt_str.day)
        
    if formats is None:
        formats = [
            "%Y-%m-%d %H:%M:%S", 
            "%Y-%m-%dT%H:%M:%S", 
            "%d/%m/%Y %H:%M",
            "%Y-%m-%d"
        ]
        
    for fmt in formats:
        try:
            return datetime.strptime(dt_str.strip(), fmt)
        except ValueError:
            continue
    return None

def normalize_text(text):
    """Removes double spaces and trims leading/trailing whitespace."""
    if not text:
        return ""
    # Strip HTML tags
    cleaned = re.sub(r"<[^>]*>", "", str(text))
    # Normalize spacing
    return " ".join(cleaned.split())

def validate_phone(phone_str):
    """Validates simple phone patterns."""
    if not phone_str:
        return False
    # Simple regex for phone numbers
    pattern = r"^\+?[0-9\s\-()]{7,20}$"
    return bool(re.match(pattern, phone_str.strip()))

def validate_email(email_str):
    """Validates email formatting."""
    if not email_str:
        return False
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email_str.strip()))
