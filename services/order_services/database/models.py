import uuid
from sqlalchemy import Boolean, Column, String, Numeric, DateTime, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from .database import Base
from core.helper import OrderStatus

class Order(Base):
    __tablename__ = 'orders'
    
    id = Column(Integer, primary_key=True)
    customer_id = Column(UUID(as_uuid=True), nullable=False) 
    restaurant_id = Column(Integer, nullable=False)
    delivery_id = Column(UUID(as_uuid=True), nullable=True) 
    delivery_address = Column(String(255), nullable=False)
    payment_method = Column(String, nullable=False)
    status = Column(String, default=OrderStatus.PENDING.value)
    total_price = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = 'order_items'
    
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
    menu_item_id = Column(Integer, nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    order = relationship("Order", back_populates="items")
