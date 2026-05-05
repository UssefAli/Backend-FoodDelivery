import enum

class PaymentStatus(enum.Enum):
    COMPLETED = "completed"
    PENDING = "pending"
    VERIFIED = "verified"

class PaymentMethod(enum.Enum):
    CREDIT_CARD = "credit_card"
    CASH_ON_DELIVERY = "cash_on_delivery"

class UserRole(enum.Enum):
    CUSTOMER = "customer"
    OWNER = "owner"
    DELIVERY = "delivery"