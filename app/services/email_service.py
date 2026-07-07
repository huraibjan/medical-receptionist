"""Email service for sending patient call notifications to clinic staff"""
import aiosmtplib
from email.message import EmailMessage
from jinja2 import Template
from typing import Optional
import logging

from app.config import settings
from app.models.call_summary import CallSummary

logger = logging.getLogger(__name__)


# HTML Email Template
EMAIL_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0; }
        .container { max-width: 650px; margin: 0 auto; padding: 20px; }
        .header { background-color: {{ header_color }}; color: white; padding: 20px; border-radius: 8px 8px 0 0; }
        .header h1 { margin: 0; font-size: 22px; }
        .header p { margin: 5px 0 0 0; opacity: 0.9; font-size: 14px; }
        .content { background-color: #f9f9f9; padding: 20px; border: 1px solid #ddd; }
        .section { margin-bottom: 20px; }
        .section h2 { color: {{ header_color }}; font-size: 16px; border-bottom: 2px solid {{ header_color }}; padding-bottom: 5px; margin-bottom: 10px; }
        .field { margin: 8px 0; display: flex; }
        .field strong { display: inline-block; min-width: 170px; color: #555; }
        .field span { color: #111; }
        .badge { display: inline-block; padding: 4px 10px; border-radius: 3px; font-weight: bold; color: white; font-size: 13px; }
        .emergency { background-color: #dc3545; }
        .urgent { background-color: #fd7e14; }
        .routine { background-color: #28a745; }
        .human-badge { background-color: #dc3545; }
        .risk-flag { background-color: #ffc107; color: #000; padding: 4px 10px; margin: 4px 4px 0 0; display: inline-block; border-radius: 3px; font-size: 13px; }
        .info-box { background-color: #e9ecef; padding: 14px; border-radius: 5px; margin: 8px 0; font-size: 14px; }
        .transcript-box { background-color: #fff; border: 1px solid #ddd; padding: 14px; border-radius: 5px; margin: 8px 0; font-size: 13px; max-height: 400px; overflow-y: auto; white-space: pre-wrap; word-wrap: break-word; }
        .footer { text-align: center; padding: 15px; color: #888; font-size: 11px; border-top: 1px solid #ddd; }
        .button { display: inline-block; padding: 10px 18px; margin: 8px 4px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px; font-size: 14px; }
        ul { margin: 5px 0; padding-left: 20px; }
        li { margin: 3px 0; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ urgency_emoji }} {{ subject_prefix }} Patient Call Report</h1>
            {% if duration_str %}
            <p>Call Duration: {{ duration_str }}</p>
            {% endif %}
        </div>
        
        <div class="content">
            <!-- Urgency Badges -->
            <div class="section">
                <span class="badge {{ urgency_class }}">{{ urgency_text }}</span>
                {% if call_summary.requires_human %}
                <span class="badge human-badge">⚠ REQUIRES HUMAN ATTENTION</span>
                {% endif %}
            </div>
            
            <!-- Patient Information -->
            <div class="section">
                <h2>👤 Patient Information</h2>
                <div class="field"><strong>Name:</strong> <span>{{ call_summary.caller_name or "Not collected" }}</span></div>
                <div class="field"><strong>Date of Birth:</strong> <span>{{ call_summary.dob or "Not collected" }}</span></div>
                <div class="field"><strong>Callback Number:</strong> <span>{{ call_summary.callback_number or "Not collected" }}</span></div>
                <div class="field"><strong>Patient Status:</strong> <span>{{ call_summary.patient_status | upper }}</span></div>
                <div class="field"><strong>Call Type:</strong> <span>{{ call_summary.call_type | upper }}</span></div>
            </div>
            
            <!-- Insurance Information -->
            {% if call_summary.insurance_plan or call_summary.insurance_member_id %}
            <div class="section">
                <h2>🏥 Insurance Information</h2>
                <div class="field"><strong>Insurance Plan:</strong> <span>{{ call_summary.insurance_plan or "Not collected" }}</span></div>
                <div class="field"><strong>Member ID:</strong> <span>{{ call_summary.insurance_member_id or "Not collected" }}</span></div>
            </div>
            {% endif %}
            
            <!-- Call Details -->
            <div class="section">
                <h2>📞 Call Details</h2>
                <div class="field"><strong>Reason for Call:</strong> <span>{{ call_summary.reason_for_call or "Not specified" }}</span></div>
                <div class="field"><strong>Disposition:</strong> <span>{{ call_summary.disposition | replace("_", " ") | upper }}</span></div>
                {% if call_summary.follow_up_eta %}
                <div class="field"><strong>Follow-up ETA:</strong> <span>{{ call_summary.follow_up_eta }}</span></div>
                {% endif %}
            </div>
            
            <!-- Risk Flags -->
            {% if call_summary.risk_flags %}
            <div class="section">
                <h2>🚩 Risk Flags</h2>
                {% for flag in call_summary.risk_flags %}
                <span class="risk-flag">{{ flag }}</span>
                {% endfor %}
            </div>
            {% endif %}
            
            <!-- Actions Taken by AI -->
            {% if call_summary.actions_taken %}
            <div class="section">
                <h2>✅ Actions Taken by AI</h2>
                <div class="info-box">
                    <ul>
                    {% for action in call_summary.actions_taken %}
                        <li>{{ action }}</li>
                    {% endfor %}
                    </ul>
                </div>
            </div>
            {% endif %}
            
            <!-- Next Steps for Staff -->
            <div class="section">
                <h2>📋 Next Steps for Staff</h2>
                <div class="info-box">
                    {{ call_summary.next_steps_for_staff or "Review call and follow up with patient" }}
                </div>
            </div>
            
            <!-- Patient Expectations -->
            {% if call_summary.patient_expectation_set %}
            <div class="section">
                <h2>💬 Patient Was Told</h2>
                <div class="info-box">
                    {{ call_summary.patient_expectation_set }}
                </div>
            </div>
            {% endif %}
            
            <!-- AI Call Summary -->
            {% if call_summary_text %}
            <div class="section">
                <h2>🤖 AI Call Summary</h2>
                <div class="info-box">
                    {{ call_summary_text }}
                </div>
            </div>
            {% endif %}
            
            <!-- Call Transcript -->
            {% if transcript %}
            <div class="section">
                <h2>📝 Call Transcript</h2>
                <div class="transcript-box">{{ transcript }}</div>
            </div>
            {% endif %}
            
            <!-- Call Recording Link -->
            {% if recording_url %}
            <div class="section" style="text-align: center;">
                <a href="{{ recording_url }}" class="button">🎧 Listen to Recording</a>
            </div>
            {% endif %}
        </div>
        
        <div class="footer">
            <p>{{ clinic_name }} — MediFront AI Receptionist</p>
            <p>Call ID: {{ call_id }}</p>
        </div>
    </div>
</body>
</html>
"""


class EmailService:
    """Service for sending email notifications to clinic staff"""
    
    def __init__(self):
        self.template = Template(EMAIL_TEMPLATE)
    
    def _get_urgency_config(self, urgency: str, requires_human: bool) -> dict:
        """Get urgency-specific email configuration"""
        configs = {
            "emergency": {
                "emoji": "🚨",
                "prefix": "EMERGENCY",
                "color": "#dc3545",
                "class": "emergency",
                "text": "EMERGENCY — 911 ADVISED",
                "priority": "1"
            },
            "urgent": {
                "emoji": "⚠️",
                "prefix": "URGENT",
                "color": "#fd7e14",
                "class": "urgent",
                "text": "URGENT — SAME-DAY CALLBACK",
                "priority": "2"
            },
            "routine": {
                "emoji": "📋",
                "prefix": "New",
                "color": "#28a745",
                "class": "routine",
                "text": "ROUTINE",
                "priority": "3"
            }
        }
        config = configs.get(urgency, configs["routine"])
        if requires_human and urgency != "emergency":
            config["priority"] = "1"
        return config
    
    def _format_duration(self, duration_ms: int) -> str:
        """Format milliseconds to readable duration"""
        if not duration_ms:
            return ""
        seconds = duration_ms // 1000
        minutes = seconds // 60
        secs = seconds % 60
        if minutes > 0:
            return f"{minutes}m {secs}s"
        return f"{secs}s"
    
    def _build_subject(self, call_summary: CallSummary, config: dict) -> str:
        """Build email subject line"""
        patient_name = call_summary.caller_name or "Unknown Patient"
        reason = call_summary.reason_for_call[:50] if call_summary.reason_for_call else ""
        if reason:
            return f"{config['emoji']} {config['prefix']} — {patient_name} — {reason}"
        return f"{config['emoji']} {config['prefix']} — {patient_name}"
    
    async def send_call_notification(
        self,
        call_summary: CallSummary,
        call_id: str,
        recording_url: Optional[str] = None,
        transcript: Optional[str] = None,
        call_summary_text: Optional[str] = None,
        duration_ms: int = 0,
        base_url: str = "http://localhost:8000"
    ) -> bool:
        """Send email notification to clinic about patient call"""
        try:
            if not settings.email_configured:
                logger.error("Email not configured. Set SMTP credentials or SENDGRID_API_KEY")
                return False
            
            config = self._get_urgency_config(call_summary.urgency, call_summary.requires_human)
            subject = self._build_subject(call_summary, config)
            
            # Render HTML
            html_body = self.template.render(
                call_summary=call_summary,
                call_id=call_id,
                recording_url=recording_url,
                transcript=transcript,
                call_summary_text=call_summary_text,
                duration_str=self._format_duration(duration_ms),
                base_url=base_url,
                clinic_name=settings.clinic_name,
                urgency_emoji=config["emoji"],
                subject_prefix=config["prefix"],
                header_color=config["color"],
                urgency_class=config["class"],
                urgency_text=config["text"]
            )
            
            if settings.use_sendgrid:
                return await self._send_via_sendgrid(subject, html_body, config["priority"])
            else:
                return await self._send_via_smtp(subject, html_body, config["priority"])
        
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}", exc_info=True)
            return False
    
    async def _send_via_smtp(self, subject: str, html_body: str, priority: str) -> bool:
        """Send email via SMTP"""
        try:
            message = EmailMessage()
            message["From"] = settings.email_from
            message["To"] = settings.clinic_email
            message["Subject"] = subject
            message["X-Priority"] = priority
            message.set_content("Please view this email in an HTML-capable email client.")
            message.add_alternative(html_body, subtype="html")
            
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_user,
                password=settings.smtp_password,
                start_tls=True
            )
            
            logger.info(f"Email sent successfully to {settings.clinic_email}")
            return True
        
        except Exception as e:
            logger.error(f"SMTP send failed: {e}")
            return False
    
    async def _send_via_sendgrid(self, subject: str, html_body: str, priority: str) -> bool:
        """Send email via SendGrid API"""
        try:
            try:
                from sendgrid import SendGridAPIClient  # type: ignore
                from sendgrid.helpers.mail import Mail  # type: ignore
            except ImportError:
                logger.error("SendGrid not installed. Run: pip install sendgrid")
                return False
            
            message = Mail(
                from_email=settings.email_from,
                to_emails=settings.clinic_email,
                subject=subject,
                html_content=html_body
            )
            
            sg = SendGridAPIClient(settings.sendgrid_api_key)
            response = sg.send(message)
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"Email sent successfully via SendGrid to {settings.clinic_email}")
                return True
            else:
                logger.error(f"SendGrid returned status {response.status_code}")
                return False
        
        except Exception as e:
            logger.error(f"SendGrid send failed: {e}")
            return False


# Global email service instance
email_service = EmailService()
