"""
Database configuration and session management for Azure SQL Database.
Optimized for production with connection pooling and retry logic.
"""

import logging
from typing import AsyncGenerator, Optional
from contextlib import asynccontextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# Synchronous engine for migrations and initial setup
sync_engine = create_engine(
    settings.DATABASE_URL.replace("+asyncpg", ""),
    poolclass=QueuePool,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    echo=settings.DEBUG,
    future=True
)

# Asynchronous engine for application use
async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    echo=settings.DEBUG,
    future=True
)

# Session makers
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=True,
    autocommit=False
)

SessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)

# Connection event listeners for monitoring
@event.listens_for(sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Set database pragmas for optimal performance."""
    if "sqlite" not in settings.DATABASE_URL:
        with dbapi_connection.cursor() as cursor:
            # Azure SQL specific optimizations
            cursor.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            cursor.execute("SET LOCK_TIMEOUT 30000")  # 30 seconds
            cursor.execute("SET QUERY_GOVERNOR_COST_LIMIT 0")

@event.listens_for(sync_engine, "checkout")
def receive_checkout(dbapi_connection, connection_record, connection_proxy):
    """Log connection checkout for monitoring."""
    logger.debug("Database connection checked out")

@event.listens_for(sync_engine, "checkin")
def receive_checkin(dbapi_connection, connection_record):
    """Log connection checkin for monitoring."""
    logger.debug("Database connection checked in")

# Retry decorator for database operations
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type((ConnectionError, TimeoutError))
)
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session with automatic retry logic.
    Yields an async database session.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error("Database session error", error=str(e), exc_info=True)
            await session.rollback()
            raise
        finally:
            await session.close()

@asynccontextmanager
async def get_db_transaction() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session with transaction management.
    Automatically commits on success, rolls back on error.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            logger.error("Database transaction error", error=str(e), exc_info=True)
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db():
    """Initialize database connection and create tables if needed."""
    try:
        # Test connection
        async with async_engine.begin() as conn:
            await conn.execute("SELECT 1")
        
        logger.info("Database connection established successfully")
        
        # Import models to ensure they're registered
        from app.models import user, document, analysis, subscription  # noqa
        
        # Create tables
        async with async_engine.begin() as conn:
            from app.models.base import Base
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Database tables created/verified successfully")
        
    except Exception as e:
        logger.error("Database initialization failed", error=str(e), exc_info=True)
        raise

async def close_db():
    """Close database connections."""
    try:
        await async_engine.dispose()
        sync_engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error("Error closing database connections", error=str(e))

# Health check function
async def check_db_health() -> bool:
    """Check if database is healthy and responsive."""
    try:
        async with async_engine.begin() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        return False
