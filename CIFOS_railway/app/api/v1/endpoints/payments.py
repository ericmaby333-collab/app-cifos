from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.models import User, Payment, Application, PaymentProvider, PaymentStatus, SiteSettings

from datetime import datetime, timezone
import uuid

router = APIRouter()

# Constantes CIFOS
TOTAL_INSCRIPTION_FEE = 90000.0
MAX_INSTALLMENTS = 3

@router.get("/status/inscription")
async def get_inscription_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Récupérer la candidature
    result = await db.execute(select(Application).where(Application.user_id == current_user.id))
    app = result.scalar_one_or_none()
    
    if not app:
        # Créer une candidature par défaut si elle n'existe pas (safe fallback)
        app = Application(id=str(uuid.uuid4()), user_id=current_user.id, registration_fee_total=TOTAL_INSCRIPTION_FEE)
        db.add(app)
        await db.commit()

    # 2. Calculer ce qui a déjà été payé (COMPLETED uniquement)
    result_paid = await db.execute(
        select(func.sum(Payment.amount)).where(
            Payment.user_id == current_user.id,
            Payment.payment_type == "inscription",
            Payment.status == PaymentStatus.COMPLETED
        )
    )
    total_paid = result_paid.scalar() or 0.0
    
    # 3. Compter le nombre de versements effectués
    result_count = await db.execute(
        select(func.count(Payment.id)).where(
            Payment.user_id == current_user.id,
            Payment.payment_type == "inscription",
            Payment.status == PaymentStatus.COMPLETED
        )
    )
    installments_used = result_count.scalar() or 0

    remaining = TOTAL_INSCRIPTION_FEE - total_paid

    return {
        "total_target": TOTAL_INSCRIPTION_FEE,
        "total_paid": total_paid,
        "remaining_amount": max(0, remaining),
        "progress_percentage": round((total_paid / TOTAL_INSCRIPTION_FEE) * 100, 2),
        "installments_used": installments_used,
        "max_installments": MAX_INSTALLMENTS,
        "installments_remaining": MAX_INSTALLMENTS - installments_used,
        "is_fully_paid": remaining <= 0
    }

@router.post("/inscription/checkout")
async def create_installment_payment(
    amount: float,
    provider: PaymentProvider = PaymentProvider.STRIPE,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Vérifier les règles
    status = await get_inscription_status(db, current_user)
    
    if status["is_fully_paid"]:
        raise HTTPException(status_code=400, detail="Les frais d'inscription sont déjà soldés.")
        
    if amount > status["remaining_amount"]:
        raise HTTPException(status_code=400, detail=f"Le montant ({amount}) dépasse le reste à payer ({status['remaining_amount']}).")

    if status["installments_used"] >= MAX_INSTALLMENTS:
        raise HTTPException(status_code=400, detail="Vous avez atteint la limite maximale de 3 versements.")

    # Créer le paiement en attente
    payment = Payment(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        amount=amount,
        currency="XOF",
        provider=provider,
        payment_type="inscription",
        description=f"Versement {status['installments_used'] + 1}/{MAX_INSTALLMENTS}",
        status=PaymentStatus.PENDING
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    # Simulation de la génération d'URL de paiement (à remplacer par appel réel Stripe/Orange/Wave)
    checkout_url = f"https://payment-gateway.com/pay?id={payment.id}&provider={provider.value}"

    return {
        "payment_id": payment.id,
        "checkout_url": checkout_url,
        "amount_to_pay": amount,
        "expected_new_total": status["total_paid"] + amount
    }