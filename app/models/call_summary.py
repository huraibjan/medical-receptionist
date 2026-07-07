"""Pydantic models for MediFront AI call summaries and Retell webhooks"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class CallSummary(BaseModel):
    """MediFront AI call summary output matching the system prompt JSON schema"""
    call_type: Literal["inbound", "outbound"]
    patient_status: Literal["new", "existing", "unknown"]
    urgency: Literal["emergency", "urgent", "routine"]
    caller_name: str = ""
    dob: str = ""
    callback_number: str = ""
    insurance_plan: str = ""
    insurance_member_id: str = ""
    reason_for_call: str = Field("", max_length=240)
    actions_taken: List[str] = Field(default_factory=list)
    disposition: Literal[
        "911_advised",
        "staff_urgent_callback",
        "routine_callback",
        "scheduled",
        "transferred",
        "voicemail_left",
        "other"
    ]
    next_steps_for_staff: str = ""
    patient_expectation_set: str = ""
    follow_up_eta: str = ""
    risk_flags: List[str] = Field(default_factory=list)
    requires_human: bool = True


class CallAnalysis(BaseModel):
    """Retell AI call analysis data"""
    call_summary: str
    user_sentiment: Optional[str] = None
    call_successful: Optional[bool] = None
    custom_analysis_data: Optional[dict] = None


class CallData(BaseModel):
    """Complete call data from Retell AI"""
    call_id: str
    agent_id: Optional[str] = None
    call_type: Optional[str] = None
    call_status: Optional[str] = None
    start_timestamp: Optional[int] = None
    end_timestamp: Optional[int] = None
    duration_ms: Optional[int] = None
    transcript: Optional[str] = None
    transcript_object: Optional[List[dict]] = None
    recording_url: Optional[str] = None
    disconnection_reason: Optional[str] = None
    metadata: Optional[dict] = None
    call_analysis: Optional[CallAnalysis] = None


class RetellWebhookEvent(BaseModel):
    """Retell AI webhook event payload"""
    event: Literal["call_started", "call_ended", "call_analyzed"]
    call: CallData


class CallResponse(BaseModel):
    """API response for call data with parsed summary"""
    call_id: str
    event_type: str
    timestamp: datetime
    call_summary: Optional[CallSummary] = None
    full_transcript: Optional[str] = None
    recording_url: Optional[str] = None
    duration_ms: Optional[int] = None
    sentiment: Optional[str] = None
    raw_data: Optional[dict] = None
