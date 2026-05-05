import enum

class OrderStatus(enum.Enum):
    PENDING = "pending"           
    PREPARING = "preparing"
    READY = "ready"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class PaymentStatus(enum.Enum):
    PAID = "paid"
    UNPAID = "unpaid"

class PaymentMethod(enum.Enum):
    CREDIT_CARD = "credit_card"
    CASH_ON_DELIVERY = "cash_on_delivery"

class UserRole(enum.Enum):
    CUSTOMER = "customer"
    OWNER = "owner"
    DELIVERY = "delivery"