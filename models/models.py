# app/models.py (updated PaymentOrder)
from sqlalchemy import Column, Integer, String, DateTime, JSON, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base
import uuid

class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # business linkages
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True, index=True)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("company_subscriptions.id"), nullable=True, index=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id"), nullable=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)

    # payment/order info
    receipt = Column(String(128), nullable=True, index=True)
    amount = Column(Integer, nullable=False)               # store paise (integer)
    currency = Column(String(10), nullable=False, default="INR")

    razorpay_order_id = Column(String(128), unique=True, index=True, nullable=True)
    razorpay_payment_id = Column(String(128), unique=True, index=True, nullable=True)
    razorpay_signature = Column(String(256), nullable=True)

    # purpose: subscription | event | topup | other
    purpose = Column(String(32), nullable=False, server_default="one_time")

    # idempotency key to avoid duplicate orders from client retry
    idempotency_key = Column(String(128), nullable=True, index=True, unique=False)

    # state & audit
    status = Column(String(32), nullable=False, server_default="created")  # created, paid, failed, refunded, cancelled
    paid_at = Column(DateTime(timezone=True), nullable=True)
    webhook_payload = Column(JSON, nullable=True)  # store raw webhook payload for audit
    extra_metadata = Column("metadata", JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider = Column(String(64), nullable=False)  # 'razorpay'
    event_type = Column(String(128), nullable=True)
    provider_event_id = Column(String(256), nullable=True, index=True)
    payload = Column(JSON, nullable=False)
    processed = Column(String(16), nullable=False, server_default="pending")  # pending, processed, failed
    processing_notes = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)

class RegistrationStage(Base):
    __tablename__ = "registration_stages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flow = Column(String(32), nullable=False)  # 'company_signup', 'event_purchase'
    payment_order_id = Column(UUID(as_uuid=True), ForeignKey("payment_orders.id"), nullable=True)
    initiator_contact = Column(JSON, nullable=True)  # { "email": "...", "mobile": "..." }
    current_stage = Column(String(32), nullable=False, server_default="initiated")
    expires_at = Column(DateTime(timezone=True), nullable=True)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
