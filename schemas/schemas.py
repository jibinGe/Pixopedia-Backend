from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from uuid import UUID

class CreateOrderRequest(BaseModel):
    amount_in_rupees: float
    currency: Optional[str] = "INR"
    receipt: Optional[str] = None
    metadata: Optional[Dict] = None
    purpose: Optional[str] = "one_time"  # subscription | event
    plan_id: Optional[UUID] = None
    company_id: Optional[UUID] = None
    subscription_id: Optional[UUID] = None
    idempotency_key: Optional[str] = None


class CreateOrderResponse(BaseModel):
    order_id: str
    amount: int
    currency: str
    razorpay_order_id: str
    key_id: str

class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class PaymentOrderOut(BaseModel):
    id: UUID
    receipt: Optional[str]
    amount: int
    currency: str
    razorpay_order_id: Optional[str]
    razorpay_payment_id: Optional[str]
    status: str
    metadata: Optional[Any]

    class Config:
        orm_mode = True
