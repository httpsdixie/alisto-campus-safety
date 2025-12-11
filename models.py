from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from passlib.context import CryptContext
from itsdangerous import URLSafeTimedSerializer
import uuid

from database import Base
from utils import utc_now

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__truncate_error=False
)

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    student_id = Column(String(20), unique=True, nullable=False)
    user_type = Column(String(20), default='Student')
    username = Column(String(80), unique=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    is_admin = Column(Boolean, default=False)
    is_super_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    reports = relationship('Report', backref='reporter', lazy='dynamic', foreign_keys='Report.user_id')
    feedbacks = relationship('Feedback', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        # Bcrypt has a 72-byte limit, truncate if necessary
        if isinstance(password, str):
            password_bytes = password.encode('utf-8')[:72]
            password = password_bytes.decode('utf-8', errors='ignore')
        self.password_hash = pwd_context.hash(password)
    
    def check_password(self, password):
        # Truncate password to match what was stored
        if isinstance(password, str):
            password_bytes = password.encode('utf-8')[:72]
            password = password_bytes.decode('utf-8', errors='ignore')
        return pwd_context.verify(password, self.password_hash)
    
    def generate_reset_token(self, secret_key):
        serializer = URLSafeTimedSerializer(secret_key)
        return serializer.dumps(self.email, salt='password-reset-salt')
    
    @staticmethod
    def verify_reset_token(token, secret_key, max_age=3600):
        serializer = URLSafeTimedSerializer(secret_key)
        try:
            email = serializer.loads(token, salt='password-reset-salt', max_age=max_age)
        except:
            return None
        return email


class Report(Base):
    __tablename__ = 'reports'
    
    id = Column(Integer, primary_key=True)
    ticket_id = Column(String(50), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    location = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True)  # Now nullable, assigned by admin
    priority = Column(String(20), nullable=True)  # Now nullable, assigned by admin
    status = Column(String(20), nullable=False, default='Submitted')  # New default status
    photo_path = Column(String(500), nullable=True)
    proof_path = Column(String(500), nullable=True)
    admin_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)  # New field for rejection reason
    assigned_staff = Column(String(120), nullable=True)  # Name of assigned staff member
    
    # Anonymous reporting fields
    is_anonymous = Column(Boolean, default=False)
    anonymous_reporter_name = Column(String(120), nullable=True)
    anonymous_reporter_email = Column(String(120), nullable=True)
    
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)  # Now nullable for anonymous reports
    assigned_admin_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    resolved_at = Column(DateTime, nullable=True)
    
    status_history = relationship('StatusHistory', backref='report', lazy='dynamic', order_by='StatusHistory.created_at.desc()')
    feedback = relationship('Feedback', backref='report', uselist=False)
    assigned_admin = relationship('User', foreign_keys=[assigned_admin_id])
    
    def __init__(self, **kwargs):
        super(Report, self).__init__(**kwargs)
        if not self.ticket_id:
            self.ticket_id = self.generate_ticket_id()
    
    @staticmethod
    def generate_ticket_id():
        timestamp = utc_now().strftime('%Y%m%d%H%M%S')
        unique_part = uuid.uuid4().hex[:8].upper()
        return f"ALT-{timestamp}-{unique_part}"


class StatusHistory(Base):
    __tablename__ = 'status_history'
    
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey('reports.id'), nullable=False)
    old_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=False)
    notes = Column(Text, nullable=True)
    changed_by_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    
    changed_by = relationship('User')


class Feedback(Base):
    __tablename__ = 'feedbacks'
    
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey('reports.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    rating = Column(Integer, nullable=False)
    comments = Column(Text, nullable=True)
    resolution_confirmed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)


class AnonymousEmailBlock(Base):
    __tablename__ = 'anonymous_email_blocks'
    
    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, nullable=False)
    blocked_by_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    
    blocked_by = relationship('User')


class Notification(Base):
    __tablename__ = 'notifications'
    
    id = Column(Integer, primary_key=True)
    type = Column(String(50), nullable=False)
    user_student_id = Column(String(20), nullable=False)
    user_name = Column(String(120), nullable=False)
    report_ticket_id = Column(String(50), nullable=True)
    report_title = Column(String(200), nullable=True)
    deletion_reason = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)



