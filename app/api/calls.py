"""API routes for call management and retrieval"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
import logging
import json

from app.models.call_summary import CallResponse, CallSummary
from app.services.retell_service import retell_service
from app.api.webhooks import extract_call_summary

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


@router.get("/calls", response_model=List[CallResponse])
async def list_calls(
    limit: int = Query(default=20, ge=1, le=100, description="Number of calls to return"),
    status: Optional[str] = Query(default=None, description="Filter by call status")
):
    """
    List recent calls with optional filtering.
    
    Query parameters:
    - limit: Number of calls to return (1-100, default: 20)
    - status: Filter by status (e.g., 'ended', 'ongoing', 'error')
    """
    try:
        calls = await retell_service.get_recent_calls(limit=limit, call_status=status)
        
        responses = []
        for call in calls:
            # Try to extract call summary from call data
            call_summary = None
            try:
                call_dict = call.model_dump() if hasattr(call, 'model_dump') else call.__dict__
                call_summary = extract_call_summary(call_dict)
            except Exception as e:
                logger.warning(f"Failed to extract summary for call {call.call_id}: {e}")
            
            response = CallResponse(
                call_id=call.call_id,
                event_type=call.call_status or "unknown",
                timestamp=call.start_timestamp if call.start_timestamp else 0,
                call_summary=call_summary,
                full_transcript=call.transcript,
                recording_url=call.recording_url,
                duration_ms=call.duration_ms,
                sentiment=call.call_analysis.user_sentiment if call.call_analysis else None,
                raw_data=None  # Don't include raw data in list view for brevity
            )
            responses.append(response)
        
        return responses
    
    except Exception as e:
        logger.error(f"Error listing calls: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch calls")


@router.get("/calls/{call_id}", response_model=CallResponse)
async def get_call(call_id: str):
    """
    Get detailed information about a specific call.
    
    Returns:
    - Full call data including transcript, recording URL, and parsed summary
    """
    try:
        call = await retell_service.get_call(call_id)
        
        if not call:
            raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
        
        # Try to extract call summary from call data
        call_summary = None
        try:
            call_dict = call.model_dump() if hasattr(call, 'model_dump') else call.__dict__
            call_summary = extract_call_summary(call_dict)
        except Exception as e:
            logger.warning(f"Failed to extract summary for call {call_id}: {e}")
        
        response = CallResponse(
            call_id=call.call_id,
            event_type=call.call_status or "unknown",
            timestamp=call.start_timestamp if call.start_timestamp else 0,
            call_summary=call_summary,
            full_transcript=call.transcript,
            recording_url=call.recording_url,
            duration_ms=call.duration_ms,
            sentiment=call.call_analysis.user_sentiment if call.call_analysis else None,
            raw_data=call.model_dump()  # Include full raw data in detail view
        )
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching call {call_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch call details")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Medical Receptionist Backend",
        "version": "1.0.0"
    }
