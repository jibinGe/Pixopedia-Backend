from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import PaymentOrder
from typing import Optional
from uuid import UUID

async def create_payment_order(db: AsyncSession, *, amount: int, currency: str,
                               receipt: Optional[str]=None,
                               razorpay_order_id: Optional[str]=None,
                               metadata: Optional[dict]=None) -> PaymentOrder:
    
    obj = PaymentOrder(
        amount=amount,
        currency=currency,
        receipt=receipt,
        razorpay_order_id=razorpay_order_id,
        extra_metadata=metadata or {},
        
        status="created"
    )
    
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj

async def get_by_razorpay_order_id(db: AsyncSession, razorpay_order_id: str) -> Optional[PaymentOrder]:
    q = select(PaymentOrder).where(PaymentOrder.razorpay_order_id == razorpay_order_id)
    resp = await db.execute(q)
    return resp.scalar_one_or_none()

async def get_by_id(db: AsyncSession, id: UUID) -> Optional[PaymentOrder]:
    q = select(PaymentOrder).where(PaymentOrder.id == id)
    resp = await db.execute(q)
    return resp.scalar_one_or_none()

async def mark_paid(db: AsyncSession, razorpay_order_id: str, razorpay_payment_id: str, signature: str):
    q = update(PaymentOrder).where(PaymentOrder.razorpay_order_id == razorpay_order_id).values(
        status="paid",
        razorpay_payment_id=razorpay_payment_id,
        razorpay_signature=signature
    ).execution_options(synchronize_session="fetch")
    await db.execute(q)
    await db.commit()
