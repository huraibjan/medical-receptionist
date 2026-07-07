#!/usr/bin/env python3
"""
Test script for Medical Receptionist Backend
Verifies configuration and dependencies
"""

import sys
from pathlib import Path

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    try:
        import fastapi
        import uvicorn
        import pydantic
        import httpx
        import aiosmtplib
        import jinja2
        from retell import Retell
        print("✅ All dependencies imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Run: pip install -r requirements.txt")
        return False


def test_config():
    """Test configuration loading"""
    print("\nTesting configuration...")
    try:
        from app.config import settings
        
        print(f"  Retell API Key: {'✅ Set' if settings.retell_api_key else '❌ Missing'}")
        print(f"  Clinic Email: {settings.clinic_email}")
        print(f"  Clinic Name: {settings.clinic_name}")
        print(f"  Email configured: {'✅ Yes' if settings.email_configured else '❌ No'}")
        
        if settings.use_sendgrid:
            print(f"  Email method: SendGrid")
        else:
            print(f"  Email method: SMTP ({settings.smtp_host})")
        
        if not settings.retell_api_key or settings.retell_api_key == "your_retell_api_key_here":
            print("⚠️  Warning: RETELL_API_KEY not configured in .env")
            return False
        
        if not settings.email_configured:
            print("⚠️  Warning: Email not configured in .env")
            return False
        
        print("✅ Configuration loaded successfully")
        return True
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False


def test_models():
    """Test Pydantic models"""
    print("\nTesting models...")
    try:
        from app.models.call_summary import CallSummary
        
        # Test valid data
        test_data = {
            "call_type": "inbound",
            "patient_status": "new",
            "urgency": "routine",
            "caller_name": "Test Patient",
            "dob": "1990-01-01",
            "callback_number": "555-0100",
            "reason_for_call": "Test",
            "disposition": "routine_callback",
            "next_steps_for_staff": "Test",
            "patient_expectation_set": "Test",
            "follow_up_eta": "Test",
            "requires_human": True,
            "actions_taken": [],
            "risk_flags": []
        }
        
        summary = CallSummary(**test_data)
        print("✅ CallSummary model validation works")
        return True
    except Exception as e:
        print(f"❌ Model error: {e}")
        return False


def test_services():
    """Test service initialization"""
    print("\nTesting services...")
    try:
        from app.services.email_service import email_service
        from app.services.retell_service import retell_service
        
        print("✅ Email service initialized")
        print("✅ Retell service initialized")
        return True
    except Exception as e:
        print(f"❌ Service error: {e}")
        return False


def check_env_file():
    """Check if .env file exists"""
    print("\nChecking environment file...")
    env_file = Path(__file__).parent / ".env"
    
    if not env_file.exists():
        print("❌ .env file not found")
        print("   Run: cp .env.example .env")
        print("   Then edit .env with your credentials")
        return False
    
    print("✅ .env file exists")
    return True


def check_ngrok():
    """Check if ngrok is installed"""
    print("\nChecking ngrok...")
    import shutil
    
    if shutil.which("ngrok"):
        print("✅ ngrok is installed")
        return True
    else:
        print("⚠️  ngrok not found")
        print("   Install: brew install ngrok/ngrok/ngrok")
        print("   Or download from: https://ngrok.com/download")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Medical Receptionist Backend - Configuration Test")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(("Environment file", check_env_file()))
    results.append(("Dependencies", test_imports()))
    results.append(("Configuration", test_config()))
    results.append(("Models", test_models()))
    results.append(("Services", test_services()))
    results.append(("ngrok", check_ngrok()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("\n🎉 All tests passed! Ready to run server.")
        print("\nNext steps:")
        print("1. Start server: ./run.sh")
        print("2. Configure Retell AI webhook with ngrok URL")
        print("3. Make a test call")
    else:
        print("\n⚠️  Some tests failed. Please fix issues before running.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
