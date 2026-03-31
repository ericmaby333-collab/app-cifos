from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import Scholarship

router = APIRouter()

@router.get("/scholarships")
async def get_public_scholarships(db: AsyncSession = Depends(get_db)):
    """
    Retourne la liste des bourses actives pour le Frontend (Home page).
    """
    result = await db.execute(
        select(Scholarship).where(Scholarship.is_active == True)
    )
    scholarships = result.scalars().all()
    return scholarships