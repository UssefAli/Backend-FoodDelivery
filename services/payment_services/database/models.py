from sqlalchemy import Column, DateTime, String, Numeric, Integer, func
from .database import Base
from core.helper import PaymentStatus

class Payment(Base):
    __tablename__ = 'payments'

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    method = Column(String, nullable=False)
    status = Column(String, default=PaymentStatus.PENDING.value) 
    created_at = Column(DateTime, server_default=func.now())

