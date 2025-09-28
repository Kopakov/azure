"""
Subscription model for Stripe payment integration and plan management.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.models.base import BaseModel


class SubscriptionStatus(PyEnum):
    """Subscription status enumeration."""
    ACTIVE = "active"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    UNPAID = "unpaid"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    TRIALING = "trialing"
    PAUSED = "paused"


class PlanType(PyEnum):
    """Plan type enumeration."""
    FREE = "free"
    BASIC = "basic"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class Subscription(BaseModel):
    """Subscription model for Stripe payment integration."""
    
    __tablename__ = "subscriptions"
    
    # User relationship
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user = relationship("User", back_populates="subscriptions")
    
    # Stripe integration
    stripe_subscription_id = Column(String(255), unique=True, nullable=True, index=True)
    stripe_customer_id = Column(String(255), nullable=True, index=True)
    stripe_price_id = Column(String(255), nullable=True)
    
    # Subscription details
    status = Column(String(50), nullable=False, default=SubscriptionStatus.FREE.value)
    plan_type = Column(String(50), nullable=False, default=PlanType.FREE.value)
    
    # Pricing
    amount = Column(Numeric(10, 2), nullable=True)  # Amount in cents
    currency = Column(String(3), default="usd", nullable=False)
    
    # Billing cycle
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    cancel_at_period_end = Column(Boolean, default=False, nullable=False)
    canceled_at = Column(DateTime, nullable=True)
    
    # Trial information
    trial_start = Column(DateTime, nullable=True)
    trial_end = Column(DateTime, nullable=True)
    
    # Usage limits
    monthly_request_limit = Column(Integer, nullable=True)
    monthly_requests_used = Column(Integer, default=0, nullable=False)
    
    # Features
    features = Column(Text, nullable=True)  # JSON string of enabled features
    
    def __repr__(self) -> str:
        return f"<Subscription(id={self.id}, user_id={self.user_id}, status={self.status})>"
    
    @property
    def is_active(self) -> bool:
        """Check if subscription is active."""
        return self.status in [
            SubscriptionStatus.ACTIVE.value,
            SubscriptionStatus.TRIALING.value
        ]
    
    @property
    def is_trial(self) -> bool:
        """Check if subscription is in trial period."""
        return self.status == SubscriptionStatus.TRIALING.value
    
    def can_make_request(self) -> bool:
        """Check if user can make a request based on limits."""
        if not self.monthly_request_limit:
            return True
        
        return self.monthly_requests_used < self.monthly_request_limit
    
    def increment_usage(self):
        """Increment monthly request usage."""
        if self.monthly_request_limit:
            self.monthly_requests_used += 1
