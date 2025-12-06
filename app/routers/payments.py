from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from schemas.schemas import CreateOrderRequest, CreateOrderResponse, VerifyPaymentRequest, PaymentOrderOut
from app.db.session import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from crud import crud
from app.core.config import settings
import razorpay
import hmac, hashlib
from typing import Dict, Optional
import json

router = APIRouter(prefix="/payments", tags=["Payments"])

razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

@router.post("/create-order", response_model=CreateOrderResponse)
async def create_order(payload: CreateOrderRequest, db: AsyncSession = Depends(get_db)):
    # Convert rupees to paise (smallest unit)
    amount_in_paise = int(round(payload.amount_in_rupees * 100))

    order_data = {
        "amount": amount_in_paise,
        "currency": payload.currency or "INR",
        "receipt": payload.receipt or None,
        "payment_capture": 1  # Razorpay captures payment automatically. If you want manual capture use 0.
    }

    try:
        razorpay_order = razorpay_client.order.create(data=order_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Razorpay order creation failed: {str(e)}")

    # Save to DB
    db_order = await crud.create_payment_order(
        db,
        amount=amount_in_paise,
        currency=order_data["currency"],
        receipt=order_data.get("receipt"),
        razorpay_order_id=razorpay_order.get("id"),
        metadata=payload.metadata,
    )

    return CreateOrderResponse(
        order_id=str(db_order.id),
        amount=db_order.amount,
        currency=db_order.currency,
        razorpay_order_id=razorpay_order.get("id"),
        key_id=settings.RAZORPAY_KEY_ID
    )

@router.post("/verify-payment", status_code=200)
async def verify_payment(payload: VerifyPaymentRequest, db: AsyncSession = Depends(get_db)):
    # Verify signature using razorpay python SDK utility
    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": payload.razorpay_order_id,
            "razorpay_payment_id": payload.razorpay_payment_id,
            "razorpay_signature": payload.razorpay_signature,
        })
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Signature verification failed")

    # mark paid
    await crud.mark_paid(db, razorpay_order_id=payload.razorpay_order_id, razorpay_payment_id=payload.razorpay_payment_id, signature=payload.razorpay_signature)
    return {"status": "ok"}

# Razorpay webhook endpoint
@router.post("/webhook", status_code=200)
async def razorpay_webhook(request: Request, x_razorpay_signature: Optional[str] = Header(None)):
    """
    Razorpay webhook endpoint. Verifies signature and processes the event.
    """
    # Read raw body bytes (important: raw body is used to compute signature)
    body_bytes = await request.body()
    if x_razorpay_signature is None:
        raise HTTPException(status_code=400, detail="Missing signature header")

    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret:
        raise HTTPException(status_code=500, detail="Webhook secret not configured")

    # Compute HMAC SHA256 of raw body using secret
    computed_signature = hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()

    # Use compare_digest for timing-attack resistant comparison
    if not hmac.compare_digest(computed_signature, x_razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Parse JSON (safe now)
    payload = json.loads(body_bytes.decode("utf-8"))

    # Optional: basic event handling (async, non-blocking)
    event = payload.get("event")
    # Example: handle payment captured / order paid
    if event in ("payment.captured", "order.paid", "payment.authorized"):
        # Extract razorpay order id & payment id depending on event structure
        try:
            payment_entity = payload["payload"]["payment"]["entity"]
            order_id = payment_entity.get("order_id")
            payment_id = payment_entity.get("id")
        except Exception:
            # fallback for order events
            order_entity = payload.get("payload", {}).get("order", {}).get("entity", {})
            order_id = order_entity.get("id")
            payment_id = None

        # TODO: lookup in DB by razorpay_order_id and update status to paid, store payload for auditing
        # await update_order_paid(order_id, payment_id, payload)

    # Save webhook payload to logs or a table for audit (recommended)
    # await save_webhook_event(payload)

    # Respond 200 immediately
    return {"status": "ok"}