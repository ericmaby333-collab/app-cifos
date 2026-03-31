import sys
import os

# Virtualenv - sera mis à jour selon le nom créé par cPanel
# Remplace XXXXX par le nom de ton virtualenv (visible dans cPanel -> Setup Python App)
VIRTUALENV_PATH = '/home/maer0318/virtualenv/public_html/api.cifos-ci.com/3.11/lib/python3.11/site-packages'
APP_PATH = '/home/maer0318/public_html/api.cifos-ci.com'

sys.path.insert(0, VIRTUALENV_PATH)
sys.path.insert(0, APP_PATH)

# Charger le .env manuellement
env_file = os.path.join(APP_PATH, '.env')
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, _, value = line.partition('=')
                os.environ.setdefault(key.strip(), value.strip())

# Importer FastAPI
from app.main import app as application
