from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.models import User, Payment, Application, PaymentProvider, PaymentStatus, SiteSettings


router = APIRouter()

@router.get("/me")
async def get_my_application(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Application).where(Application.user_id == current_user.id))
    application = result.scalar_one_or_none()
    
    if not application:
        # Créer une candidature vide si elle n'existe pas
        new_app = Application(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            application_number=f"CIFOS-{datetime.now().year}-{str(uuid.uuid4())[:6].upper()}"
        )
        db.add(new_app)
        await db.commit()
        await db.refresh(new_app)
        return new_app
        
    return application

@router.put("/me/status")
async def update_application_status(
    new_status: ApplicationStatus,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Application).where(Application.user_id == current_user.id))
    application = result.scalar_one_or_none()
    
    if not application:
        raise HTTPException(status_code=404, detail="Candidature introuvable")
        
    application.status = new_status
    await db.commit()
    return {"message": "Statut mis à jour"}