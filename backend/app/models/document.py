"""
Document model for file uploads and content management.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, LargeBinary
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.models.base import BaseModel


class DocumentType(PyEnum):
    """Document type enumeration."""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"
    HTML = "html"
    URL = "url"


class DocumentStatus(PyEnum):
    """Document processing status enumeration."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    ARCHIVED = "archived"


class Document(BaseModel):
    """Document model for file uploads and content management."""
    
    __tablename__ = "documents"
    
    # User relationship
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user = relationship("User", back_populates="documents")
    
    # Document metadata
    title = Column(String(500), nullable=False)
    filename = Column(String(500), nullable=True)
    file_size = Column(Integer, nullable=True)  # Size in bytes
    file_type = Column(String(50), nullable=False)
    mime_type = Column(String(100), nullable=True)
    
    # Content
    content = Column(Text, nullable=True)  # Extracted text content
    raw_content = Column(LargeBinary, nullable=True)  # Original file content
    
    # Processing status
    status = Column(String(50), nullable=False, default=DocumentStatus.UPLOADED.value)
    processing_error = Column(Text, nullable=True)
    processed_at = Column(DateTime, nullable=True)
    
    # Document properties
    page_count = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    language = Column(String(10), nullable=True)
    
    # Source information
    source_url = Column(String(1000), nullable=True)  # For URL documents
    source_type = Column(String(50), nullable=True)  # upload, url, api
    
    # Tags and categorization
    tags = Column(Text, nullable=True)  # JSON string of tags
    category = Column(String(100), nullable=True)
    
    # Access control
    is_public = Column(Boolean, default=False, nullable=False)
    is_shared = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    analyses = relationship("Analysis", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Document(id={self.id}, title={self.title}, user_id={self.user_id})>"
    
    @property
    def is_processed(self) -> bool:
        """Check if document is fully processed."""
        return self.status == DocumentStatus.PROCESSED.value
    
    @property
    def is_processing(self) -> bool:
        """Check if document is currently being processed."""
        return self.status == DocumentStatus.PROCESSING.value
    
    @property
    def has_failed(self) -> bool:
        """Check if document processing has failed."""
        return self.status == DocumentStatus.FAILED.value
    
    def mark_processing(self):
        """Mark document as being processed."""
        self.status = DocumentStatus.PROCESSING.value
    
    def mark_processed(self):
        """Mark document as successfully processed."""
        self.status = DocumentStatus.PROCESSED.value
        self.processed_at = datetime.utcnow()
    
    def mark_failed(self, error_message: str):
        """Mark document processing as failed."""
        self.status = DocumentStatus.FAILED.value
        self.processing_error = error_message
