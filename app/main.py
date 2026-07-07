"""Main FastAPI application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from contextlib import asynccontextmanager

from app.config import settings
from app.api import webhooks, calls

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Medical Receptionist Backend...")
    logger.info(f"Retell API Key configured: {bool(settings.retell_api_key)}")
    logger.info(f"Email configured: {settings.email_configured}")
    logger.info(f"Clinic email: {settings.clinic_email}")
    
    if not settings.email_configured:
        logger.warning("⚠️  Email not configured! Set SMTP credentials or SENDGRID_API_KEY in .env")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Medical Receptionist Backend...")


# Create FastAPI app
app = FastAPI(
    title="Medical Receptionist Backend",
    description="Real-time webhook receiver for Retell AI MediFront voice assistant",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS (adjust origins for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else ["https://retellai.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(webhooks.router, tags=["webhooks"])
app.include_router(calls.router, tags=["calls"])


@app.get("/")
async def root():
    """Root endpoint with service information"""
    return {
        "service": "Medical Receptionist Backend",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "webhook": "/webhook (POST) - Receive Retell AI events",
            "webhook_info": "/webhook (GET) - Webhook configuration info",
            "list_calls": "/api/calls (GET) - List recent calls",
            "get_call": "/api/calls/{call_id} (GET) - Get call details",
            "health": "/api/health (GET) - Health check"
        },
        "config": {
            "retell_configured": bool(settings.retell_api_key),
            "email_configured": settings.email_configured,
            "clinic_email": settings.clinic_email,
            "clinic_name": settings.clinic_name
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Medical Receptionist Backend",
        "version": "1.0.0"
    }


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
