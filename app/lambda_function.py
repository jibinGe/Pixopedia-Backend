# lambda_function.py
# This expects your FastAPI app object to be at app.main:app OR adjust import accordingly.

try:
    # prefer explicit import path — adjust if your app is at app.main:app
    from app.main import app
except Exception:
    # fallback — attempt to import 'app' in root
    from main import app

from mangum import Mangum

handler = Mangum(app)
