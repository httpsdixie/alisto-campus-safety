"""
Utility functions for Alisto! Campus Safety Reporting System
"""
from datetime import datetime, timezone

def utc_now():
    """Get current UTC time - replacement for deprecated datetime.utcnow()"""
    return datetime.now(timezone.utc).replace(tzinfo=None)