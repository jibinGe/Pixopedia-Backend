from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.models import PaymentOrder
from typing import Optional
from uuid import UUID
from datetime import datetime
from models.models import WebhookEvent

async def create_payment_order(db: AsyncSession, *, amount, currency="INR", receipt=None,
                               razorpay_order_id=None, metadata=None, purpose="one_time",
                               plan_id=None, company_id=None, subscription_id=None, idempotency_key=None):
    # idempotency: if idempotency_key provided, try to find existing created payment
    if idempotency_key:
        existing = await db.scalar(select(PaymentOrder).where(PaymentOrder.idempotency_key==idempotency_key))
        if existing:
            return existing

    payment = PaymentOrder(
        amount=amount,
        currency=currency,
        receipt=receipt,
        razorpay_order_id=razorpay_order_id,
        extra_metadata=metadata,
        purpose=purpose,
        plan_id=plan_id,
        company_id=company_id,
        subscription_id=subscription_id,
        idempotency_key=idempotency_key,
        status="created",
    )
    db.add(payment)
    await db.flush()
    return payment

async def get_by_razorpay_order_id(db: AsyncSession, razorpay_order_id: str) -> Optional[PaymentOrder]:
    q = select(PaymentOrder).where(PaymentOrder.razorpay_order_id == razorpay_order_id)
    resp = await db.execute(q)
    return resp.scalar_one_or_none()

async def get_by_id(db: AsyncSession, id: UUID) -> Optional[PaymentOrder]:
    q = select(PaymentOrder).where(PaymentOrder.id == id)
    resp = await db.execute(q)
    return resp.scalar_one_or_none()

async def mark_paid(db: AsyncSession, *, razorpay_order_id, razorpay_payment_id, signature, webhook_payload=None):
    # find payment_order
    payment = await db.scalar(select(PaymentOrder).where(PaymentOrder.razorpay_order_id == razorpay_order_id))
    if not payment:
        # optionally create a new payment record or log for manual reconciliation
        raise SomeError("Payment order not found")

    if payment.status == "paid":
        # idempotent
        return payment

    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = signature
    payment.status = "paid"
    payment.paid_at = datetime.utcnow()
    if webhook_payload:
        payment.webhook_payload = webhook_payload

    db.add(payment)

    # If this payment is for a subscription -> activate subscription
    if payment.subscription_id:
        subscription = await db.scalar(select(CompanySubscription).where(CompanySubscription.id == payment.subscription_id))
        if subscription and subscription.status != "active":
            subscription.status = "active"
            subscription.starts_at = datetime.utcnow()
            subscription.current_period_end = calc_period_end(datetime.utcnow(), subscription.plan.billing_cycle)
            db.add(subscription)

    # Link to company if present: set company.status active
    if payment.company_id:
        company = await db.scalar(select(Company).where(Company.id == payment.company_id))
        if company and company.status != 'active':
            company.status = 'active'
            db.add(company)

    await db.flush()
    return payment

async def process_webhook_event(db: AsyncSession, payload: dict, provider='razorpay'):
    # persist raw webhook
    web = WebhookEvent(provider=provider, event_type=payload.get('event'), payload=payload, processed='pending')
    db.add(web)
    await db.flush()

    # extract order id or payment id robustly
    order_id = extract_order_id_from_payload(payload)  # check payment.entity.order_id or order.entity.id
    payment_id = extract_payment_id_from_payload(payload)

    if not order_id:
        web.processing_notes = "no order id found"
        web.processed = "failed"
        await db.flush()
        return web

    payment = await db.scalar(select(PaymentOrder).where(PaymentOrder.razorpay_order_id == order_id))

    if not payment:
        web.processing_notes = "no matching payment order"
        web.processed = "pending"  # or failed depending on policy
        await db.flush()
        return web

    # idempotency: if already paid -> mark webhook processed
    if payment.status == "paid":
        web.processing_notes = "payment already paid"
        web.processed = "processed"
        web.processed_at = datetime.utcnow()
        await db.flush()
        return web

    # mark paid (re-use mark_paid)
    await mark_paid(db, razorpay_order_id=order_id, razorpay_payment_id=payment_id, signature=None, webhook_payload=payload)
    web.processed = "processed"
    web.processed_at = datetime.utcnow()
    await db.flush()
    return web
