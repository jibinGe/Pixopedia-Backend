# app/models.py
from sqlalchemy import Column, Integer, String, DateTime, JSON, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base
import uuid

class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    receipt = Column(String(128), nullable=True, index=True)
    amount = Column(Integer, nullable=False)
    currency = Column(String(10), nullable=False, default="INR")
    razorpay_order_id = Column(String(128), unique=True, index=True, nullable=True)
    razorpay_payment_id = Column(String(128), unique=True, index=True, nullable=True)
    razorpay_signature = Column(String(256), nullable=True)
    status = Column(String(32), nullable=False, server_default="created")
    extra_metadata = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
