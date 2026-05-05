from sqlalchemy import Column, String, Numeric, Integer, Boolean, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from .database import Base

class Restaurant(Base):
    __tablename__ = 'restaurants'
    
    id = Column(Integer, primary_key=True)
    owner_id = Column(UUID(as_uuid=True), nullable=False) 
    name = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    
    items = relationship("MenuItem", back_populates="restaurant")

class MenuItem(Base):
    __tablename__ = 'menu_items'
    
    id = Column(Integer, primary_key=True)
    restaurant_id = Column(Integer, ForeignKey('restaurants.id'), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    price = Column(Numeric(10, 2), nullable=False) 
    is_available = Column(Boolean, default=True)

    restaurant = relationship("Restaurant", back_populates="items")