import httpx
from app.core.config import settings
from typing import Optional

class MobileMoneyService:
    def __init__(self):
        # Configuration Orange
        self.orange_merchant_key = settings.ORANGE_MERCHANT_KEY
        self.orange_api_key = settings.ORANGE_API_KEY
        self.orange_url = "https://api.orange.com/orange-money-webpay/dev/v1" # Sandbox

        # Configuration Wave
        self.wave_secret_key = settings.WAVE_SECRET_KEY
        self.wave_url = "https://api.wave.com/v1/checkout"

    async def initiate_orange_payment(self, amount: int, phone_number: str, order_id: str):
        headers = {
            "Authorization": f"Bearer {self.orange_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "merchant_key": self.orange_merchant_key,
            "amount": amount,
            "currency": "XOF",
            "order_id": order_id,
            "return_url": f"{settings.BACKEND_CORS_ORIGINS[0]}/payment/orange/return",
            "cancel_url": f"{settings.BACKEND_CORS_ORIGINS[0]}/payment/orange/cancel",
            # CORRECTION: URL complète pour le webhook
            "notif_url": f"{settings.BACKEND_URL}{settings.API_V1_STR}/payments/webhook/orange",
            "language": "fr",
            "payer": {
                "phone_number": phone_number
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(f"{self.orange_url}/webpayment", json=payload, headers=headers)
            if response.status_code == 201:
                return response.json()
            else:
                raise Exception(f"Orange API Error: {response.text}")

    async def initiate_wave_payment(self, amount: int, client_reference: str):
        headers = {
            "Authorization": f"Bearer {self.wave_secret_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "amount": amount,
            "currency": "XOF",
            "client_reference": client_reference,
            "error_message": "Erreur de paiement",
            "success_message": "Paiement réussi !"
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(self.wave_url, json=payload, headers=headers)
            return response.json()

mm_service = MobileMoneyService()