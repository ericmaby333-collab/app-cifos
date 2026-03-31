from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "CIFOS API"
    
    # Sécurité
    SECRET_KEY: str 
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 heures
    ALGORITHM: str = "HS256"
    
    # Base de données
    DATABASE_URL: str 
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "https://cifos-ci.com"]

    # AJOUT: URL du Backend pour les Webhooks
    BACKEND_URL: str = "http://localhost:8000"

    # Emails
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str
    SMTP_PASSWORD: str
    EMAILS_FROM_EMAIL: str
    EMAILS_FROM_NAME: str = "CIFOS Team"

    # Paiements - Stripe
    STRIPE_API_KEY: str
    STRIPE_WEBHOOK_SECRET: str

    # Paiements - Mobile Money
    ORANGE_MERCHANT_KEY: str = ""
    ORANGE_API_KEY: str = ""
    WAVE_SECRET_KEY: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()