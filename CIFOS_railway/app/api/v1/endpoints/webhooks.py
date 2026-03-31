from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.config import settings
from app.models.models import Payment, PaymentStatus
import stripe

router = APIRouter()


@router.post("/orange")
async def orange_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """
    Point de terminaison appelé par Orange Money.
    URL complète : /api/v1/webhooks/orange
    """
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    notif_token = data.get("notif_token")
    payment_id = data.get("order_id")

    if not notif_token:
        raise HTTPException(status_code=400, detail="Token manquant")

    print(f"Webhook Orange reçu - Token: {notif_token}, Data: {data}")

    result = await db.execute(
        select(Payment).where(
            (Payment.provider_payment_id == notif_token) |
            (Payment.id == payment_id)
        )
    )
    payment = result.scalar_one_or_none()

    if not payment:
        print(f"Paiement introuvable pour le token: {notif_token}")
        return {"status": "ignored"}

    if payment.status == PaymentStatus.COMPLETED:
        return {"status": "already_processed"}

    payment.status = PaymentStatus.COMPLETED
    payment.completed_at = datetime.now(timezone.utc)
    await db.commit()

    return {"status": "success"}


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """
    Point de terminaison pour Stripe.
    URL complète : /api/v1/webhooks/stripe
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if not sig_header:
        raise HTTPException(status_code=400, detail="Signature Stripe manquante")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Payload invalide")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Signature Stripe invalide")

    print(f"Webhook Stripe reçu: {event['type']}")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        stripe_session_id = session.get("id")

        result = await db.execute(
            select(Payment).where(Payment.stripe_session_id == stripe_session_id)
        )
        payment = result.scalar_one_or_none()

        if payment and payment.status != PaymentStatus.COMPLETED:
            payment.status = PaymentStatus.COMPLETED
            payment.completed_at = datetime.now(timezone.utc)
            await db.commit()
            print(f"Paiement Stripe {stripe_session_id} confirme.")

    elif event["type"] == "checkout.session.expired":
        session = event["data"]["object"]
        stripe_session_id = session.get("id")

        result = await db.execute(
            select(Payment).where(Payment.stripe_session_id == stripe_session_id)
        )
        payment = result.scalar_one_or_none()

        if payment and payment.status == PaymentStatus.PENDING:
            payment.status = PaymentStatus.FAILED
            await db.commit()

    return {"status": "received"}
