"""
Redis configuration and session management for caching and session storage.
Optimized for production with connection pooling and retry logic.
"""

import json
import logging
from typing import Any, Optional, Union
from contextlib import asynccontextmanager

import redis.asyncio as redis
from redis.asyncio import ConnectionPool
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# Redis connection pool
redis_pool: Optional[ConnectionPool] = None
redis_client: Optional[redis.Redis] = None

async def init_redis():
    """Initialize Redis connection pool and client."""
    global redis_pool, redis_client
    
    try:
        # Create connection pool
        redis_pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_POOL_SIZE,
            retry_on_timeout=True,
            socket_keepalive=True,
            socket_keepalive_options={},
            health_check_interval=30
        )
        
        # Create Redis client
        redis_client = redis.Redis(
            connection_pool=redis_pool,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True
        )
        
        # Test connection
        await redis_client.ping()
        
        logger.info("Redis connection established successfully")
        
    except Exception as e:
        logger.error("Redis initialization failed", error=str(e), exc_info=True)
        raise

async def close_redis():
    """Close Redis connections."""
    global redis_client, redis_pool
    
    try:
        if redis_client:
            await redis_client.close()
        if redis_pool:
            await redis_pool.disconnect()
        logger.info("Redis connections closed")
    except Exception as e:
        logger.error("Error closing Redis connections", error=str(e))

# Retry decorator for Redis operations
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type((redis.ConnectionError, redis.TimeoutError))
)
async def redis_operation(operation_name: str, operation_func, *args, **kwargs):
    """Execute Redis operation with retry logic."""
    try:
        return await operation_func(*args, **kwargs)
    except Exception as e:
        logger.error(
            "Redis operation failed",
            operation=operation_name,
            error=str(e),
            exc_info=True
        )
        raise

class RedisService:
    """Redis service with common operations and error handling."""
    
    def __init__(self):
        if not redis_client:
            raise RuntimeError("Redis not initialized. Call init_redis() first.")
        self.client = redis_client
    
    async def get(self, key: str) -> Optional[str]:
        """Get value by key."""
        return await redis_operation("get", self.client.get, key)
    
    async def set(
        self, 
        key: str, 
        value: Union[str, dict, list], 
        expire: Optional[int] = None
    ) -> bool:
        """Set key-value pair with optional expiration."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        
        return await redis_operation(
            "set", 
            self.client.set, 
            key, 
            value, 
            ex=expire
        )
    
    async def delete(self, key: str) -> bool:
        """Delete key."""
        return await redis_operation("delete", self.client.delete, key)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return await redis_operation("exists", self.client.exists, key)
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for key."""
        return await redis_operation("expire", self.client.expire, key, seconds)
    
    async def ttl(self, key: str) -> int:
        """Get time to live for key."""
        return await redis_operation("ttl", self.client.ttl, key)
    
    async def hget(self, name: str, key: str) -> Optional[str]:
        """Get hash field value."""
        return await redis_operation("hget", self.client.hget, name, key)
    
    async def hset(self, name: str, key: str, value: Union[str, dict, list]) -> int:
        """Set hash field value."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        
        return await redis_operation("hset", self.client.hset, name, key, value)
    
    async def hgetall(self, name: str) -> dict:
        """Get all hash fields and values."""
        return await redis_operation("hgetall", self.client.hgetall, name)
    
    async def hdel(self, name: str, *keys: str) -> int:
        """Delete hash fields."""
        return await redis_operation("hdel", self.client.hdel, name, *keys)
    
    async def lpush(self, name: str, *values: Union[str, dict, list]) -> int:
        """Push values to list head."""
        processed_values = []
        for value in values:
            if isinstance(value, (dict, list)):
                processed_values.append(json.dumps(value))
            else:
                processed_values.append(value)
        
        return await redis_operation("lpush", self.client.lpush, name, *processed_values)
    
    async def rpop(self, name: str) -> Optional[str]:
        """Pop value from list tail."""
        return await redis_operation("rpop", self.client.rpop, name)
    
    async def llen(self, name: str) -> int:
        """Get list length."""
        return await redis_operation("llen", self.client.llen, name)
    
    async def sadd(self, name: str, *values: str) -> int:
        """Add values to set."""
        return await redis_operation("sadd", self.client.sadd, name, *values)
    
    async def srem(self, name: str, *values: str) -> int:
        """Remove values from set."""
        return await redis_operation("srem", self.client.srem, name, *values)
    
    async def smembers(self, name: str) -> set:
        """Get all set members."""
        return await redis_operation("smembers", self.client.smembers, name)
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment key value."""
        return await redis_operation("incr", self.client.incrby, key, amount)
    
    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement key value."""
        return await redis_operation("decr", self.client.decrby, key, amount)
    
    async def pipeline(self):
        """Get Redis pipeline for batch operations."""
        return self.client.pipeline()

# Global Redis service instance
redis_service = RedisService()

# Health check function
async def check_redis_health() -> bool:
    """Check if Redis is healthy and responsive."""
    try:
        await redis_client.ping()
        return True
    except Exception as e:
        logger.error("Redis health check failed", error=str(e))
        return False

# Cache decorator
def cache_result(expire: int = 300, key_prefix: str = ""):
    """
    Decorator to cache function results in Redis.
    
    Args:
        expire: Cache expiration time in seconds (default: 5 minutes)
        key_prefix: Prefix for cache keys
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_result = await redis_service.get(cache_key)
            if cached_result:
                try:
                    return json.loads(cached_result)
                except json.JSONDecodeError:
                    # If JSON decode fails, treat as string
                    return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await redis_service.set(cache_key, result, expire=expire)
            
            return result
        
        return wrapper
    return decorator
