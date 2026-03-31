from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime, timezone
import uuid
import enum

# --- FONCTIONS UTILITAIRES ---

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)

# --- ENUMS ---

class UserRole(str, enum.Enum):
    STUDENT = "student"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"

class ApplicationStatus(str, enum.Enum):
    PENDING = "pending"
    DOCUMENTS_SUBMITTED = "documents_submitted"
    TESTS_SCHEDULED = "tests_scheduled"
    TESTS_COMPLETED = "tests_completed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"

class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

class ScholarshipType(str, enum.Enum):
    EXCELLENCE = "excellence"
    MOBILITE = "mobilite"
    LOCALE = "locale"

class PaymentProvider(str, enum.Enum):
    STRIPE = "stripe"
    ORANGE_MONEY = "orange_money"
    WAVE = "wave"

class NotificationType(str, enum.Enum):
    WELCOME = "welcome"
    APPLICATION_STATUS = "application_status"
    PAYMENT_SUCCESS = "payment_success"
    PAYMENT_REMINDER = "payment_reminder"
    DOCUMENT_VERIFIED = "document_verified"
    TEST_SCHEDULED = "test_scheduled"
    TEST_REMINDER = "test_reminder"
    SCHOLARSHIP_AWARDED = "scholarship_awarded"
    GENERAL = "general"

# --- MODELES PRINCIPAUX ---

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(50))
    date_of_birth = Column(DateTime)
    role = Column(SQLEnum(UserRole), default=UserRole.STUDENT)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # --- Informations Académiques ---
    current_class = Column(String(50))
    school_name = Column(String(255))
    average_grade = Column(Float)
    target_country = Column(String(100)) # AJOUTÉ
    
    # --- Informations Parents (AJOUTÉ) ---
    parent_lastname = Column(String(100))
    parent_firstname = Column(String(100))
    parent_phone = Column(String(50))
    parent_profession = Column(String(100))
    parent_email = Column(String(255))
    
    # --- Préférences ---
    email_notifications = Column(Boolean, default=True)
    
    # --- Relations ---
    applications = relationship("Application", back_populates="user")
    documents = relationship("Document", back_populates="user")
    payments = relationship("Payment", back_populates="user")
    course_progress = relationship("CourseProgress", back_populates="user")
    password_resets = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")

class Scholarship(Base):
    __tablename__ = "scholarships"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    type = Column(SQLEnum(ScholarshipType), nullable=False)
    description = Column(Text)
    coverage_percentage = Column(Integer, default=100)
    tuition_covered = Column(Boolean, default=True)
    visa_fees_covered = Column(Boolean, default=False)
    flight_covered = Column(Boolean, default=False)
    insurance_covered = Column(Boolean, default=False)
    housing_months = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    
    applications = relationship("Application", back_populates="scholarship")

class Application(Base):
    __tablename__ = "applications"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    scholarship_id = Column(String, ForeignKey("scholarships.id"))
    status = Column(SQLEnum(ApplicationStatus), default=ApplicationStatus.PENDING)
    application_number = Column(String(50), unique=True)
    notes = Column(Text)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    
    # AJOUT: Frais d'inscription
    registration_fee_total = Column(Float, default=0.0)
    
    # --- Relations ---
    user = relationship("User", back_populates="applications")
    scholarship = relationship("Scholarship", back_populates="applications")
    
    # AJOUT: Relations vers Documents et Paiements
    documents = relationship("Document", back_populates="application", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="application", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # AJOUT: Lien vers l'application
    application_id = Column(String, ForeignKey("applications.id"), nullable=True)
    
    name = Column(String(255), nullable=False)
    document_type = Column(String(100)) # bulletin, diplome, identite, etc.
    file_path = Column(String(500))
    is_verified = Column(Boolean, default=False)
    uploaded_at = Column(DateTime, default=utc_now)
    
    # --- Relations ---
    user = relationship("User", back_populates="documents")
    application = relationship("Application", back_populates="documents")

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # AJOUT: Lien vers l'application
    application_id = Column(String, ForeignKey("applications.id"), nullable=True)
    
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="XOF")
    description = Column(String(255))
    payment_type = Column(String(50))  # inscription, examen, etc.
    status = Column(SQLEnum(PaymentStatus), default=PaymentStatus.PENDING)
    
    # AJOUT: Provider et ID générique
    provider = Column(SQLEnum(PaymentProvider), default=PaymentProvider.STRIPE)
    provider_payment_id = Column(String(255)) # Générique pour Orange/Wave
    stripe_session_id = Column(String(255))   # Spécifique Stripe
    
    created_at = Column(DateTime, default=utc_now)
    completed_at = Column(DateTime)
    
    # --- Relations ---
    user = relationship("User", back_populates="payments")
    application = relationship("Application", back_populates="payments")

# --- MODELS SÉCURITÉ & AUTHENTIFICATION ---

class PasswordResetToken(Base):
    """Modèle pour la réinitialisation du mot de passe"""
    __tablename__ = "password_reset_tokens"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    token = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utc_now)
    
    user = relationship("User", back_populates="password_resets")

# --- MODELS LMS (Cours) ---

class Course(Base):
    __tablename__ = "courses"
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    total_modules = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    
    progress = relationship("CourseProgress", back_populates="course")

class CourseProgress(Base):
    __tablename__ = "course_progress"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    course_id = Column(String, ForeignKey("courses.id"), nullable=False)
    completed_modules = Column(Integer, default=0)
    progress_percentage = Column(Float, default=0.0)
    last_accessed = Column(DateTime, default=utc_now)
    
    user = relationship("User", back_populates="course_progress")
    course = relationship("Course", back_populates="progress")

# --- MODÈLES CONTENU & ADMIN ---

class University(Base):
    __tablename__ = "universities"
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    country = Column(String(100), nullable=False)
    city = Column(String(100))
    website = Column(String(255))
    is_partner = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

class ContactMessage(Base):
    __tablename__ = "contact_messages"
    id = Column(String, primary_key=True, default=generate_uuid)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(50))
    subject = Column(String(255))
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

class SiteSettings(Base):
    """Modèle pour les configurations dynamiques (Logo, API Keys, etc.)"""
    __tablename__ = "site_settings"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    type = Column(SQLEnum(NotificationType), default=NotificationType.GENERAL)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    is_email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime)
    created_at = Column(DateTime, default=utc_now)
    
    user = relationship("User", backref="notifications")

class EmailTemplate(Base):
    __tablename__ = "email_templates"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    type = Column(SQLEnum(NotificationType), unique=True, nullable=False)
    subject = Column(String(255), nullable=False)
    body_html = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)