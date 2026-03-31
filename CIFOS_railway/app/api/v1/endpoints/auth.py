from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel, EmailStr, Field
import uuid

from app.core.database import get_db
from app.core.security import get_password_hash, verify_password, create_access_token
# CORRECTION IMPORT: Tous les modèles sont dans models.py
from app.models.models import User, PasswordResetToken, Application 
from app.schemas.user import UserCreate, UserResponse
from app.services.email_service import send_email, render_email_template
from app.core.config import settings

router = APIRouter()

# --- SCHEMAS ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)

# --- ROUTES AUTHENTIFICATION ---

@router.post("/register", response_model=UserResponse)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    # Vérifier si l'email existe
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="L'utilisateur avec cet email existe déjà."
        )
    
    # Créer l'utilisateur
    user_obj = {
        "email": user_in.email,
        "password_hash": get_password_hash(user_in.password),
        "first_name": user_in.first_name,
        "last_name": user_in.last_name,
        "phone": user_in.phone,
        "current_class": user_in.current_class,
        "school_name": user_in.school_name,
        "target_country": user_in.target_country,
        "parent_lastname": user_in.parent_lastname,
        "parent_firstname": user_in.parent_firstname,
        "parent_phone": user_in.parent_phone,
        "parent_profession": user_in.parent_profession,
        "parent_email": user_in.parent_email,
        "role": "student",
        "is_active": True
    }
    
    db_user = User(**user_obj)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    
    # Créer la candidature associée avec les frais par défaut
    app_number = f"CIFOS-{datetime.now().year}-{str(uuid.uuid4())[:8].upper()}"
    application = Application(
        id=str(uuid.uuid4()),
        user_id=db_user.id,
        application_number=app_number,
        registration_fee_total=90000.0 # Frais fixes à 90k
    )
    db.add(application)
    await db.commit()
    
    # Email de bienvenue
    try:
        html_content = render_email_template("welcome.html", {
            "first_name": db_user.first_name,
            "application_number": app_number,
            "app_url": settings.BACKEND_CORS_ORIGINS[0]
        })
        await send_email(db_user.email, "Bienvenue chez CIFOS", html_content)
    except Exception as e:
        print(f"Erreur email: {e}") 
        
    return db_user

@router.post("/login")
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Identifiants invalides")
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Compte désactivé")
    
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": UserResponse.model_validate(user)}

# --- ROUTES MOT DE PASSE OUBLIÉ (VERSION CORRIGÉE) ---

@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    1. Vérifie si l'email existe.
    2. Génère un token unique.
    3. Enregistre le token en base avec expiration.
    4. Envoie un email (ici log console).
    """
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if user:
        # Nettoyer les anciens tokens de cet utilisateur
        await db.execute(
            delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
        
        # Générer un nouveau token
        reset_token = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        db_token = PasswordResetToken(
            user_id=user.id,
            token=reset_token,
            expires_at=expires_at
        )
        db.add(db_token)
        await db.commit()

        # Lien de reset (vers le Frontend)
        reset_link = f"{settings.BACKEND_CORS_ORIGINS[0]}/reset-password?token={reset_token}"
        
        print(f"🔗 LIEN DE RESET MOT DE PASSE : {reset_link}")
        
        # Simulation envoi email
        # await send_email(user.email, "Réinitialisation mot de passe", f"Cliquez ici : {reset_link}")

    return {"message": "Si cet email existe, un lien a été envoyé."}

@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Change le mot de passe si le token est valide.
    """
    # 1. Chercher le token
    result = await db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token == request.token)
    )
    token_obj = result.scalar_one_or_none()

    if not token_obj:
        raise HTTPException(status_code=400, detail="Token invalide.")
    
    if token_obj.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Token expiré.")

    # 2. Récupérer l'utilisateur
    user_result = await db.execute(select(User).where(User.id == token_obj.user_id))
    user = user_result.scalar_one_or_none()

    if user:
        user.password_hash = get_password_hash(request.new_password)
        
        # Supprimer le token utilisé
        await db.delete(token_obj)
        
        await db.commit()
        return {"message": "Mot de passe modifié avec succès."}
    
    raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

# Alias pratique : /auth/me retourne l'utilisateur connecté
from app.core.deps import get_current_user

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
