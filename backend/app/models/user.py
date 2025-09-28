"""
User model for authentication and user management.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class User(BaseModel):
    """User model for authentication and profile management."""
    
    __tablename__ = "users"
    
    # Clerk integration fields
    clerk_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Basic profile information
    email = Column(String(255), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    full_name = Column(String(200), nullable=True)
    
    # Profile details
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)
    organization = Column(String(200), nullable=True)
    role = Column(String(100), nullable=True)  # researcher, student, professor, etc.
    
    # Account status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    email_verified_at = Column(DateTime, nullable=True)
    
    # Preferences
    timezone = Column(String(50), default="UTC", nullable=False)
    language = Column(String(10), default="en", nullable=False)
    
    # Usage tracking
    total_requests = Column(Integer, default=0, nullable=False)
    last_active_at = Column(DateTime, nullable=True)
    
    # Relationships
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, clerk_id={self.clerk_id})>"
    
    @property
    def display_name(self) -> str:
        """Get display name for the user."""
        if self.full_name:
            return self.full_name
        elif self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        else:
            return self.email.split("@")[0]
    
    def increment_usage(self):
        """Increment user's total request count."""
        self.total_requests += 1
        self.last_active_at = datetime.utcnow()
