import os
import uuid
import shutil
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.core.database import get_db
from app.core.config import settings
# Si tu as suivi mes conseils, get_current_admin est dans core/deps
from app.core.deps import get_current_admin 
from app.models.models import SiteSettings

router = APIRouter()

# --- CONFIGURATION UPLOAD ---
UPLOAD_DIR = "static/uploads"
# Créer le dossier s'il n'existe pas au démarrage
os.makedirs(UPLOAD_DIR, exist_ok=True)

# --- SCHEMAS ---

class ContactUpdate(BaseModel):
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    address: Optional[str] = None
class GenericSettingUpdate(BaseModel):
    key: str
    value: str   

# --- ROUTES PUBLIQUES ---

@router.get("/public/contact-info")
async def get_public_contact_info(db: AsyncSession = Depends(get_db)):
    """Récupération des infos pour le Frontend (Public)"""
    
    keys_to_fetch = ["contact_email", "contact_phone", "whatsapp_number", "address", "logo_url"]
    result = await db.execute(select(SiteSettings).where(SiteSettings.key.in_(keys_to_fetch)))
    settings_list = result.scalars().all()
    
    # Formatage en dictionnaire simple
    return {s.key: s.value for s in settings_list}

# --- ROUTES ADMIN ---

@router.put("/admin/contact-info")
async def update_contact_info(
    data: ContactUpdate,
    db: AsyncSession = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """Mise à jour des informations de contact CIFOS (Admin uniquement)"""
    
    updates = data.model_dump(exclude_unset=True)
    
    for key, value in updates.items():
        result = await db.execute(select(SiteSettings).where(SiteSettings.key == key))
        setting = result.scalar_one_or_none()
        
        if setting:
            setting.value = value
        else:
            # Créer le setting s'il n'existe pas
            new_setting = SiteSettings(key=key, value=value)
            db.add(new_setting)
            
    await db.commit()
    return {"message": "Informations de contact mises à jour avec succès"}
@router.get("/admin/settings")
async def get_admin_settings(
    db: AsyncSession = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """Récupère tous les settings pour l'admin"""
    result = await db.execute(select(SiteSettings))
    settings_list = result.scalars().all()
    # Convertir en liste de dicos
    return [{"key": s.key, "value": s.value} for s in settings_list]

@router.put("/admin/settings")
async def update_admin_setting(
    data: GenericSettingUpdate,
    db: AsyncSession = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """Met à jour un setting générique (Clé API, Frais, etc.)"""
    result = await db.execute(select(SiteSettings).where(SiteSettings.key == data.key))
    setting = result.scalar_one_or_none()
    
    if setting:
        setting.value = data.value
    else:
        new_setting = SiteSettings(key=data.key, value=data.value)
        db.add(new_setting)
        
    await db.commit()
    return {"message": "Setting updated"}
@router.post("/admin/upload-logo")
async def upload_logo(
    file: UploadFile = File(..., description="Image logo (max 2MB)"),
    db: AsyncSession = Depends(get_db),
    admin = Depends(get_current_admin) # Protection Admin
):
    """
    Permet d'uploader un fichier image pour le logo.
    Sauvegarde le fichier et met à jour la clé 'logo_url' dans SiteSettings.
    """
    
    # 1. Vérifier l'extension du fichier
    filename = file.filename
    if not filename:
        raise HTTPException(status_code=400, detail="Nom de fichier invalide")
        
    ext = filename.split(".")[-1].lower()
    if ext not in ["png", "jpg", "jpeg", "webp"]:
        raise HTTPException(status_code=400, detail="Format de fichier non supporté. Utilisez png, jpg ou webp.")

    # Vérifier la taille du fichier (max 2 MB)
    MAX_SIZE = 2 * 1024 * 1024  # 2 MB
    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="Fichier trop volumineux. Maximum 2 MB.")
    # Réinitialiser le curseur après lecture
    import io
    file.file = io.BytesIO(file_bytes)

    # 2. Générer un nom unique pour éviter les écrasements
    new_filename = f"logo_{uuid.uuid4().hex}.{ext}"
    file_location = os.path.join(UPLOAD_DIR, new_filename)

    # 3. Sauvegarder le fichier sur le disque
    try:
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la sauvegarde: {str(e)}")

    # 4. Construire l'URL publique
    file_url = f"{settings.BACKEND_URL}/static/uploads/{new_filename}"

    # 5. Mettre à jour la base de données
    result = await db.execute(select(SiteSettings).where(SiteSettings.key == "logo_url"))
    setting = result.scalar_one_or_none()
    
    if setting:
        setting.value = file_url
    else:
        new_setting = SiteSettings(key="logo_url", value=file_url)
        db.add(new_setting)
        
    await db.commit()

    return {"message": "Logo mis à jour", "logo_url": file_url}