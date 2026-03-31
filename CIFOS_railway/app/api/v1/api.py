from fastapi import APIRouter

# Importation de tous les routeurs depuis le dossier 'endpoints'
from app.api.v1.endpoints import auth
from app.api.v1.endpoints import users
from app.api.v1.endpoints import applications
from app.api.v1.endpoints import payments
from app.api.v1.endpoints import payments_mm  # Orange Money & Wave
from app.api.v1.endpoints import webhooks     # Stripe & Orange Webhooks
from app.api.v1.endpoints import settings     # Contact, Logo, Admin Config
# IMPORT BOURSES AJOUTÉ
from app.api.v1.endpoints import scholarships 

api_router = APIRouter()

# --- INCLUSION DES ROUTERS ---

# 1. Authentification
# Routes : /auth/register, /auth/login, /auth/forgot-password, /auth/reset-password
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# 2. Utilisateurs
# Routes : /users/me, /users/me (update)
api_router.include_router(users.router, prefix="/users", tags=["Users"])

# 3. Candidatures
# Routes : /applications/me, /applications/{id}/submit
api_router.include_router(applications.router, prefix="/applications", tags=["Applications"])

# 4. Bourses (NOUVEAU)
# Routes : /scholarships (Liste des bourses pour la Home)
api_router.include_router(scholarships.router, tags=["Scholarships"])

# 5. Paiements (Généraux - Stripe, Statuts)
# Routes : /payments/status/inscription, /payments/inscription/checkout
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])

# 6. Paiements Mobile Money (Orange, Wave)
# Routes : /payments/orange/initialize, /payments/wave/checkout
api_router.include_router(payments_mm.router, prefix="/payments", tags=["Mobile Money"])

# 7. Webhooks (Retours banques/fournisseurs)
# Routes : /webhooks/orange, /webhooks/stripe
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])

# 8. Paramètres & Admin
# Routes : /public/contact-info, /admin/settings, /admin/upload-logo
api_router.include_router(settings.router, tags=["Settings"])