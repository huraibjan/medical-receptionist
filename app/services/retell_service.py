"""Retell AI service for fetching call data and interacting with Retell API"""
import httpx
from typing import Optional, List, Dict, Any
import logging

from app.config import settings
from app.models.call_summary import CallData

logger = logging.getLogger(__name__)


class RetellService:
    """Service for interacting with Retell AI API"""
    
    BASE_URL = "https://api.retellai.com"
    
    def __init__(self):
        self.api_key = settings.retell_api_key
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def get_call(self, call_id: str) -> Optional[CallData]:
        """Fetch a specific call by ID"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/v2/get-call/{call_id}",
                    headers=self.headers,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return CallData(**data)
                else:
                    logger.error(f"Failed to fetch call {call_id}: {response.status_code} - {response.text}")
                    return None
        
        except Exception as e:
            logger.error(f"Error fetching call {call_id}: {e}")
            return None
    
    async def list_calls(
        self,
        limit: int = 50,
        filter_criteria: Optional[Dict[str, Any]] = None
    ) -> List[CallData]:
        """List calls with optional filtering"""
        try:
            payload = {
                "limit": min(limit, 1000),  # Max 1000 per Retell API
                "filter_criteria": filter_criteria or {}
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.BASE_URL}/v2/list-calls",
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    calls = data.get("calls", [])
                    return [CallData(**call) for call in calls]
                else:
                    logger.error(f"Failed to list calls: {response.status_code} - {response.text}")
                    return []
        
        except Exception as e:
            logger.error(f"Error listing calls: {e}")
            return []
    
    async def get_recent_calls(
        self,
        limit: int = 20,
        call_status: Optional[str] = None
    ) -> List[CallData]:
        """Get recent calls, optionally filtered by status"""
        filter_criteria = {}
        if call_status:
            filter_criteria["call_status"] = call_status
        
        return await self.list_calls(limit=limit, filter_criteria=filter_criteria)
    
    def verify_webhook_signature(self, signature: str, payload: bytes) -> bool:
        """Verify Retell webhook signature"""
        try:
            from retell import Retell
            client = Retell(api_key=self.api_key)
            return client.verify(signature, payload)
        except Exception as e:
            logger.error(f"Webhook signature verification failed: {e}")
            return False


# Global retell service instance
retell_service = RetellService()
