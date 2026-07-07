"""Webhook endpoint for receiving real-time Retell AI events"""
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import json
import logging

from app.models.call_summary import CallSummary
from app.services.email_service import email_service

logger = logging.getLogger(__name__)

router = APIRouter()


def extract_call_summary(call_data: dict) -> CallSummary:
    """
    Extract structured patient data from Retell webhook payload.
    
    Uses multiple sources:
    1. custom_analysis_data (structured fields extracted by Retell)
    2. call_analysis.call_summary (plain text summary from Retell)
    3. Transcript text as fallback
    """
    call_analysis = call_data.get("call_analysis", {}) or {}
    custom_data = call_analysis.get("custom_analysis_data", {}) or {}
    summary_text = call_analysis.get("call_summary", "") or ""
    transcript = call_data.get("transcript", "") or ""
    
    # Log what data we received from Retell
    logger.info(f"📋 call_summary text: {summary_text[:200]}...")
    logger.info(f"📋 custom_analysis_data keys: {list(custom_data.keys())}")
    logger.info(f"📋 user_sentiment: {call_analysis.get('user_sentiment')}")
    logger.info(f"📋 call_successful: {call_analysis.get('call_successful')}")
    
    # Determine urgency from custom data or sentiment
    urgency = custom_data.get("urgency", "routine").lower()
    if urgency not in ("emergency", "urgent", "routine"):
        # Try to infer from summary text
        text_lower = summary_text.lower()
        if any(w in text_lower for w in ["emergency", "911", "chest pain", "can't breathe", "severe bleeding"]):
            urgency = "emergency"
        elif any(w in text_lower for w in ["urgent", "severe pain", "same-day", "asap"]):
            urgency = "urgent"
        else:
            urgency = "routine"
    
    # Determine disposition
    disposition = custom_data.get("disposition", "other").lower()
    valid_dispositions = [
        "911_advised", "staff_urgent_callback", "routine_callback",
        "scheduled", "transferred", "voicemail_left", "other"
    ]
    if disposition not in valid_dispositions:
        if urgency == "emergency":
            disposition = "911_advised"
        elif urgency == "urgent":
            disposition = "staff_urgent_callback"
        else:
            disposition = "routine_callback"
    
    # Determine patient status
    patient_status = custom_data.get("patient_status", "unknown").lower()
    if patient_status not in ("new", "existing", "unknown"):
        patient_status = "unknown"
    
    # Determine call type
    call_type = "inbound"
    if call_data.get("call_type") == "phone_call":
        direction = call_data.get("direction", "inbound")
        call_type = "outbound" if direction == "outbound" else "inbound"
    
    # Build risk flags
    risk_flags = custom_data.get("risk_flags", [])
    if isinstance(risk_flags, str):
        risk_flags = [f.strip() for f in risk_flags.split(",") if f.strip()]
    
    # Build actions taken
    actions_taken = custom_data.get("actions_taken", [])
    if isinstance(actions_taken, str):
        actions_taken = [a.strip() for a in actions_taken.split(",") if a.strip()]
    if not actions_taken:
        actions_taken = ["AI receptionist handled the call"]
    
    # Requires human attention
    requires_human = custom_data.get("requires_human", True)
    if isinstance(requires_human, str):
        requires_human = requires_human.lower() in ("true", "yes", "1")
    
    # Preferred appointment time
    preferred_time = custom_data.get("preferred_appointment_time", "")
    
    # Build the summary
    call_summary = CallSummary(
        call_type=call_type,
        patient_status=patient_status,
        urgency=urgency,
        caller_name=custom_data.get("caller_name", ""),
        dob=custom_data.get("dob", ""),
        callback_number=custom_data.get("callback_number", ""),
        insurance_plan=custom_data.get("insurance_plan", ""),
        insurance_member_id=custom_data.get("insurance_member_id", ""),
        reason_for_call=custom_data.get("reason_for_call", summary_text[:240]),
        actions_taken=actions_taken,
        disposition=disposition,
        next_steps_for_staff=custom_data.get("next_steps_for_staff", "Review call and follow up with patient"),
        patient_expectation_set=custom_data.get("patient_expectation_set", ""),
        follow_up_eta=custom_data.get("follow_up_eta", ""),
        risk_flags=risk_flags,
        requires_human=requires_human
    )
    
    logger.info(
        f"✅ Extracted: name={call_summary.caller_name}, "
        f"urgency={call_summary.urgency}, "
        f"reason={call_summary.reason_for_call[:50]}..."
    )
    
    return call_summary


async def process_call_event(event_data: dict, base_url: str):
    """Process call event and send email notification"""
    try:
        event = event_data.get("event")
        call = event_data.get("call", {})
        call_id = call.get("call_id")
        
        logger.info(f"Processing {event} event for call {call_id}")
        
        # Process both call_ended and call_analyzed events
        if event == "call_started":
            logger.info(f"📞 Call started: {call_id}")
            return
        
        if event == "call_ended":
            logger.info(f"📞 Call ended: {call_id} (duration: {call.get('duration_ms', 0)}ms)")
            # call_ended may have transcript but not analysis yet
            # Still process it in case call_analyzed doesn't come
        
        if event == "call_analyzed":
            logger.info(f"📊 Call analyzed: {call_id}")
        
        # Skip very short calls (less than 5 seconds)
        duration = call.get("duration_ms", 0) or 0
        if duration < 5000 and event == "call_ended":
            logger.info(f"⏭️ Skipping very short call ({duration}ms)")
            return
        
        # For call_ended without analysis, wait for call_analyzed
        call_analysis = call.get("call_analysis", {})
        if event == "call_ended" and not call_analysis:
            logger.info("⏳ call_ended has no analysis, waiting for call_analyzed event")
            return
        
        # Extract structured data from Retell's analysis
        call_summary = extract_call_summary(call)
        
        # Send email notification to clinic
        success = await email_service.send_call_notification(
            call_summary=call_summary,
            call_id=call_id,
            recording_url=call.get("recording_url"),
            transcript=call.get("transcript", ""),
            call_summary_text=call_analysis.get("call_summary", "") if call_analysis else "",
            duration_ms=duration,
            base_url=base_url
        )
        
        if success:
            logger.info(f"✅ Email notification sent for call {call_id}")
        else:
            logger.error(f"❌ Failed to send email notification for call {call_id}")
    
    except Exception as e:
        logger.error(f"Error processing call event: {e}", exc_info=True)


@router.post("/webhook")
async def retell_webhook(
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Webhook endpoint for receiving real-time Retell AI events.
    
    Receives events:
    - call_started: When a call begins
    - call_ended: When a call completes
    - call_analyzed: When call analysis is ready
    
    Processes events asynchronously to avoid timeout issues 
    (Retell expects response within 10 seconds).
    """
    try:
        # Get raw body for logging
        body = await request.body()
        body_str = body.decode()
        
        # Log webhook receipt
        logger.info(f"📥 Webhook received from IP: {request.client.host}")
        logger.info(f"📥 Full payload: {body_str[:1000]}")
        
        # Parse webhook payload
        payload = json.loads(body_str)
        event_type = payload.get("event")
        call_id = payload.get("call", {}).get("call_id")
        
        logger.info(f"📞 Event: {event_type} | Call ID: {call_id}")
        
        # Get base URL for links in emails
        base_url = f"{request.url.scheme}://{request.url.netloc}"
        
        # Process event in background to respond quickly
        background_tasks.add_task(process_call_event, payload, base_url)
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "received",
                "event": event_type,
                "call_id": call_id
            }
        )
    
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in webhook: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Webhook processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/webhook")
async def webhook_info():
    """
    GET endpoint for webhook configuration info.
    Used to verify webhook URL is reachable.
    """
    return {
        "service": "Medical Receptionist - Retell AI Webhook",
        "status": "active",
        "events_supported": ["call_started", "call_ended", "call_analyzed"],
        "instructions": "Configure this URL in Retell AI dashboard webhook settings"
    }
