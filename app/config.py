"""Configuration management using pydantic-settings"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Retell AI Configuration
    retell_api_key: str
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Email Configuration (SMTP)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from: str = "receptionist@clinic.com"
    
    # SendGrid (alternative to SMTP)
    sendgrid_api_key: Optional[str] = None
    
    # Clinic Configuration
    clinic_email: str
    clinic_name: str = "Medical Clinic"
    
    # Optional: Database
    database_url: Optional[str] = None
    
    @property
    def use_sendgrid(self) -> bool:
        """Check if SendGrid should be used instead of SMTP"""
        return self.sendgrid_api_key is not None
    
    @property
    def email_configured(self) -> bool:
        """Check if email is properly configured"""
        if self.use_sendgrid:
            return True
        return all([self.smtp_user, self.smtp_password])


# Global settings instance
settings = Settings()
