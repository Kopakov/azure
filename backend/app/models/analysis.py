"""
Analysis model for AI-powered document analysis and LLM interactions.
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.models.base import BaseModel


class AnalysisType(PyEnum):
    """Analysis type enumeration."""
    SUMMARIZATION = "summarization"
    QUESTION_ANSWERING = "question_answering"
    TRANSLATION = "translation"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    KEYWORD_EXTRACTION = "keyword_extraction"
    CLASSIFICATION = "classification"
    CUSTOM = "custom"


class AnalysisStatus(PyEnum):
    """Analysis status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LLMProvider(PyEnum):
    """LLM provider enumeration."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    COHERE = "cohere"
    AZURE_OPENAI = "azure_openai"


class Analysis(BaseModel):
    """Analysis model for AI-powered document analysis."""
    
    __tablename__ = "analyses"
    
    # User and document relationships
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user = relationship("User", back_populates="analyses")
    
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=True, index=True)
    document = relationship("Document", back_populates="analyses")
    
    # Analysis details
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    analysis_type = Column(String(50), nullable=False)
    
    # Input parameters
    input_text = Column(Text, nullable=True)
    input_parameters = Column(JSON, nullable=True)  # Custom parameters for the analysis
    
    # Processing status
    status = Column(String(50), nullable=False, default=AnalysisStatus.PENDING.value)
    progress = Column(Integer, default=0, nullable=False)  # Progress percentage (0-100)
    
    # LLM configuration
    llm_provider = Column(String(50), nullable=False)
    llm_model = Column(String(100), nullable=False)
    llm_parameters = Column(JSON, nullable=True)  # Model-specific parameters
    
    # Results
    result_text = Column(Text, nullable=True)
    result_data = Column(JSON, nullable=True)  # Structured results
    confidence_score = Column(Integer, nullable=True)  # Confidence score (0-100)
    
    # Processing metadata
    processing_time = Column(Integer, nullable=True)  # Processing time in milliseconds
    tokens_used = Column(Integer, nullable=True)  # Number of tokens used
    cost = Column(Integer, nullable=True)  # Cost in cents
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Timestamps
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    def __repr__(self) -> str:
        return f"<Analysis(id={self.id}, type={self.analysis_type}, status={self.status})>"
    
    @property
    def is_completed(self) -> bool:
        """Check if analysis is completed."""
        return self.status == AnalysisStatus.COMPLETED.value
    
    @property
    def is_processing(self) -> bool:
        """Check if analysis is currently processing."""
        return self.status == AnalysisStatus.PROCESSING.value
    
    @property
    def has_failed(self) -> bool:
        """Check if analysis has failed."""
        return self.status == AnalysisStatus.FAILED.value
    
    @property
    def can_retry(self) -> bool:
        """Check if analysis can be retried."""
        return (
            self.has_failed and 
            self.retry_count < self.max_retries
        )
    
    def start_processing(self):
        """Mark analysis as started processing."""
        self.status = AnalysisStatus.PROCESSING.value
        self.started_at = datetime.utcnow()
        self.progress = 0
    
    def update_progress(self, progress: int):
        """Update analysis progress."""
        self.progress = min(100, max(0, progress))
    
    def complete_processing(self, result_text: str = None, result_data: dict = None):
        """Mark analysis as completed."""
        self.status = AnalysisStatus.COMPLETED.value
        self.completed_at = datetime.utcnow()
        self.progress = 100
        
        if result_text:
            self.result_text = result_text
        if result_data:
            self.result_data = result_data
    
    def fail_processing(self, error_message: str):
        """Mark analysis as failed."""
        self.status = AnalysisStatus.FAILED.value
        self.error_message = error_message
        self.retry_count += 1
    
    def cancel_processing(self):
        """Cancel analysis processing."""
        self.status = AnalysisStatus.CANCELLED.value
