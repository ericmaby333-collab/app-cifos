from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.mm_service import mm_service
from app.models.models import User, Payment, Application, PaymentProvider, PaymentStatus, SiteSettingsr
from sqlalchemy import select
import uuid

router = APIRouter()

@router.post("/orange/initialize")
async def pay_with_orange(
    amount: int, 
    phone_number: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Créer l'enregistrement de paiement en base
    payment_id = str(uuid.uuid4())
    payment = Payment(
        id=payment_id,
        user_id=current_user.id,
        amount=amount,
        currency="XOF",
        provider=PaymentProvider.ORANGE_MONEY,
        status="pending",
        description="Frais de dossier - Orange Money"
    )
    db.add(payment)
    await db.commit()

    # 2. Appeler le service Orange
    try:
        orange_response = await mm_service.initiate_orange_payment(amount, phone_number, payment_id)
        
        # 3. Mettre à jour le paiement avec l'ID retourné par Orange
        payment.provider_payment_id = orange_response.get("payment_token") 
        # Ou selon la structure de réponse d'Orange
        await db.commit()

        return {
            "payment_url": orange_response.get("payment_url"), # URL où rediriger l'utilisateur
            "payment_id": payment_id
        }
    except Exception as e:
        # Marquer le paiement comme échoué
        payment.status = "failed"
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/wave/checkout")
async def pay_with_wave(
    amount: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Logique similaire pour Wave
    payment_id = str(uuid.uuid4())
    payment = Payment(
        id=payment_id,
        user_id=current_user.id,
        amount=amount,
        currency="XOF",
        provider=PaymentProvider.WAVE,
        status="pending"
    )
    db.add(payment)
    await db.commit()

    try:
        wave_response = await mm_service.initiate_wave_payment(amount, payment_id)
        
        # Wave renvoie souvent un 'wave_checkout_url' direct
        return {
            "checkout_url": wave_response.get("wave_checkout_url"),
            "payment_id": payment_id
        }
    except Exception as e:
        payment.status = "failed"
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))