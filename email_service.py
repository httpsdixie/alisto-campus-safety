import smtplib
import os
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import settings

logger = logging.getLogger(__name__)



def send_email(to_email: str, subject: str, html_content: str) -> bool:
    """Send email using Gmail SMTP"""
    try:
        gmail_user = os.environ.get('GMAIL_USER')
        gmail_app_password = os.environ.get('GMAIL_APP_PASSWORD')
        
        if not gmail_user or not gmail_app_password:
            logger.warning(f"Email skipped: Gmail credentials not configured")
            logger.warning(f"Please set GMAIL_USER and GMAIL_APP_PASSWORD in .env file")
            return False
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"Alisto! Campus Safety <{gmail_user}>"
        msg['To'] = to_email
        
        # Attach HTML content
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Send via Gmail SMTP
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(gmail_user, gmail_app_password)
            server.send_message(msg)
        
        logger.info(f"Email sent to {to_email} - {subject}")
        return True
        
    except Exception as e:
        logger.error(f"Email failed to {to_email}: {str(e)}")
        return False



def send_status_update(user, report, old_status: str, new_status: str) -> bool:
    if new_status == 'Rejected':
        subject = f"Report Not Approved - {report.ticket_id}"
    elif new_status == 'In Progress':
        subject = f"Report Approved - {report.ticket_id}"
    else:
        subject = f"Report Status Update - {report.ticket_id}"
    status_color = 'green' if new_status == 'Resolved' else '#FFD700' if new_status == 'In Progress' else '#dc3545' if new_status == 'Rejected' else '#8B0000'
    message = ''
    if new_status == 'Resolved':
        message = '<p>Your issue has been resolved! Please log in to confirm and provide feedback.</p>'
    elif new_status == 'In Progress':
        message = '<p>Your report has been reviewed and accepted! It has been assigned a category and priority level, and our maintenance team is now working on your reported issue.</p>'
    elif new_status == 'Rejected':
        rejection_reason = getattr(report, 'rejection_reason', 'No specific reason provided.')
        message = f'''
        <div style="background: #f8d7da; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #dc3545;">
            <p><strong>Your report has been reviewed but cannot be processed at this time.</strong></p>
            <p><strong>Reason:</strong> {rejection_reason}</p>
        </div>
        <p>If you believe this decision was made in error or if you have additional information, please contact the campus safety team directly or submit a new report with more details.</p>
        '''

    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #8B0000, #FFD700); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">Alisto!</h1>
            <p style="color: white; margin: 5px 0;">EVSU-OC Campus Safety Reporting System</p>
        </div>
        <div style="padding: 20px; background: #f9f9f9;">
            <h2 style="color: #8B0000;">Report Status Updated</h2>
            <p>Dear {user.full_name},</p>
            <p>Your report status has been updated.</p>
            <div style="background: white; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #8B0000;">
                <p><strong>Ticket ID:</strong> {report.ticket_id}</p>
                <p><strong>Title:</strong> {report.title}</p>
                <p><strong>Previous Status:</strong> {old_status}</p>
                <p><strong>New Status:</strong> <span style="color: {status_color}; font-weight: bold;">{new_status}</span></p>
            </div>
            {message}
            <p>Thank you for your patience!</p>
        </div>
        <div style="background: #8B0000; padding: 10px; text-align: center;">
            <p style="color: white; margin: 0; font-size: 12px;">EVSU-OC Campus Safety Team</p>
        </div>
    </div>
    """
    return send_email(user.email, subject, html_content)

def send_feedback_request(user, report) -> bool:
    subject = f"Feedback Request - {report.ticket_id}"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #8B0000, #FFD700); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">Alisto!</h1>
            <p style="color: white; margin: 5px 0;">EVSU-OC Campus Safety Reporting System</p>
        </div>
        <div style="padding: 20px; background: #f9f9f9;">
            <h2 style="color: #8B0000;">Your Report Has Been Resolved!</h2>
            <p>Dear {user.full_name},</p>
            <p>Great news! Your report has been marked as resolved.</p>
            <div style="background: white; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #8B0000;">
                <p><strong>Ticket ID:</strong> {report.ticket_id}</p>
                <p><strong>Title:</strong> {report.title}</p>
                <p><strong>Location:</strong> {report.location}</p>
            </div>
            <p>We'd love to hear your feedback! Please log in to:</p>
            <ul>
                <li>Confirm the resolution</li>
                <li>Rate your experience</li>
                <li>Leave any comments</li>
            </ul>
            <p>Your feedback helps us improve our campus safety services!</p>
        </div>
        <div style="background: #8B0000; padding: 10px; text-align: center;">
            <p style="color: white; margin: 0; font-size: 12px;">EVSU-OC Campus Safety Team</p>
        </div>
    </div>
    """
    return send_email(user.email, subject, html_content)

def send_password_reset(user, reset_url: str) -> bool:
    subject = "Password Reset Request - Alisto!"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #8B0000, #FFD700); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">Alisto!</h1>
            <p style="color: white; margin: 5px 0;">EVSU-OC Campus Safety Reporting System</p>
        </div>
        <div style="padding: 20px; background: #f9f9f9;">
            <h2 style="color: #8B0000;">Password Reset Request</h2>
            <p>Dear {user.full_name},</p>
            <p>We received a request to reset your password for your Alisto! account.</p>
            <div style="text-align: center; margin: 25px 0;">
                <a href="{reset_url}" style="background: #8B0000; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Reset My Password</a>
            </div>
            <p style="color: #666; font-size: 14px;">This link will expire in <strong>1 hour</strong>.</p>
            <p style="color: #666; font-size: 14px;">If you didn't request a password reset, ignore this email. Your password will remain unchanged.</p>
            <div style="background: #fff3cd; padding: 10px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #FFD700;">
                <p style="margin: 0; font-size: 13px;"><strong>Security Tip:</strong> Never share your password with anyone.</p>
            </div>
        </div>
        <div style="background: #8B0000; padding: 10px; text-align: center;">
            <p style="color: white; margin: 0; font-size: 12px;">EVSU-OC Campus Safety Team</p>
        </div>
    </div>
    """
    return send_email(user.email, subject, html_content)




def send_anonymous_confirmation(email: str, name: str, report) -> bool:
    """Send confirmation email for anonymous reports"""
    subject = f"Report Submitted Successfully - {report.ticket_id}"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #8B0000, #FFD700); padding: 20px; text-align: center;">
            <h1 style="color: white; margin: 0;">Alisto!</h1>
            <p style="color: white; margin: 5px 0;">EVSU-OC Campus Safety Reporting System</p>
        </div>
        <div style="padding: 20px; background: #f9f9f9;">
            <h2 style="color: #8B0000;">Report Submitted Successfully!</h2>
            <p>Dear {name},</p>
            <p>Thank you for submitting an anonymous safety report. Your report has been received and will be reviewed by our campus safety team.</p>
            <div style="background: white; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #8B0000;">
                <p><strong>Ticket ID:</strong> {report.ticket_id}</p>
                <p><strong>Title:</strong> {report.title}</p>
                <p><strong>Location:</strong> {report.location}</p>
                <p><strong>Status:</strong> Submitted</p>
                <p><strong>Submitted:</strong> {report.created_at.strftime('%B %d, %Y at %I:%M %p')}</p>
            </div>
            <div style="background: #d4edda; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #28a745;">
                <p style="margin: 0;"><strong>What happens next?</strong></p>
                <ul style="margin: 10px 0 0 0; padding-left: 20px;">
                    <li>Our team will review your report within 24-48 hours</li>
                    <li>If accepted, work will begin on resolving the issue</li>
                    <li>You can track your report status anytime using your Ticket ID</li>
                </ul>
            </div>
            <div style="background: #fff3cd; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #FFD700;">
                <p style="margin: 0;"><strong>💡 Consider Creating an Account</strong></p>
                <p style="margin: 10px 0 0 0;">Creating an account gives you:</p>
                <ul style="margin: 5px 0 0 0; padding-left: 20px;">
                    <li>Real-time status updates via email</li>
                    <li>Ability to view all your reports in one place</li>
                    <li>Option to provide feedback when issues are resolved</li>
                    <li>Faster report submission for future issues</li>
                </ul>
            </div>
            <p><strong>Track Your Report:</strong> You can check the status of your report anytime by visiting our tracking page and entering your Ticket ID: <strong>{report.ticket_id}</strong></p>
            <p>Thank you for helping keep our campus safe!</p>
        </div>
        <div style="background: #8B0000; padding: 10px; text-align: center;">
            <p style="color: white; margin: 0; font-size: 12px;">EVSU-OC Campus Safety Team</p>
        </div>
    </div>
    """
    return send_email(email, subject, html_content)
