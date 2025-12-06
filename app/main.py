# app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.routers import payments 
from app.db.session import engine, Base
import asyncio
from mangum import Mangum

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    # docs_url=None,          
    # redoc_url=None,         
    # openapi_url=None        
)


app.include_router(payments.router)

@app.get("/ping", summary="Health check")
async def ping():
    return {"status": "ok", "message": "pong"}

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

handler = Mangum(app)
