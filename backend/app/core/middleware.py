"""
Production-ready middleware for security, performance, and monitoring.
"""

import time
import uuid
from typing import Callable, Optional
from urllib.parse import urlparse

import structlog
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings
from app.core.redis import redis_service

logger = structlog.get_logger()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for comprehensive request logging and tracing."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID for tracing
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Start timing
        start_time = time.time()
        
        # Log request start
        logger.info(
            "Request started",
            request_id=request_id,
            method=request.method,
            url=str(request.url),
            client_ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Log request completion
            logger.info(
                "Request completed",
                request_id=request_id,
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                process_time=process_time,
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            return response
            
        except Exception as e:
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Log request error
            logger.error(
                "Request failed",
                request_id=request_id,
                method=request.method,
                url=str(request.url),
                error=str(e),
                process_time=process_time,
                exc_info=True,
            )
            
            # Return error response
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "Internal server error",
                    "request_id": request_id,
                },
                headers={"X-Request-ID": request_id}
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting using Redis."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.requests_per_minute = settings.RATE_LIMIT_REQUESTS
        self.window_seconds = settings.RATE_LIMIT_WINDOW
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks and metrics
        if request.url.path in ["/health", "/metrics"]:
            return await call_next(request)
        
        # Get client identifier
        client_ip = request.client.host if request.client else "unknown"
        user_id = getattr(request.state, "user_id", None)
        
        # Use user_id if available, otherwise use IP
        identifier = user_id or client_ip
        
        # Check rate limit
        if not await self._check_rate_limit(identifier):
            logger.warning(
                "Rate limit exceeded",
                identifier=identifier,
                client_ip=client_ip,
                user_id=user_id,
                path=request.url.path,
            )
            
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please try again later.",
                    "retry_after": self.window_seconds,
                },
                headers={"Retry-After": str(self.window_seconds)}
            )
        
        return await call_next(request)
    
    async def _check_rate_limit(self, identifier: str) -> bool:
        """Check if identifier is within rate limit."""
        try:
            key = f"rate_limit:{identifier}"
            current_requests = await redis_service.get(key)
            
            if current_requests is None:
                # First request in window
                await redis_service.set(key, "1", expire=self.window_seconds)
                return True
            
            current_count = int(current_requests)
            if current_count >= self.requests_per_minute:
                return False
            
            # Increment counter
            await redis_service.incr(key)
            return True
            
        except Exception as e:
            logger.error("Rate limit check failed", error=str(e), exc_info=True)
            # Allow request if rate limiting fails
            return True


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware for adding security headers."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        # Content Security Policy
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none';"
        )
        response.headers["Content-Security-Policy"] = csp
        
        # HTTPS enforcement in production
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response


class PerformanceMiddleware(BaseHTTPMiddleware):
    """Middleware for performance monitoring and optimization."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Track active connections
        from app.main import ACTIVE_CONNECTIONS
        ACTIVE_CONNECTIONS.inc()
        
        try:
            # Process request
            response = await call_next(request)
            
            # Add performance headers
            response.headers["X-Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["X-Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            
            return response
            
        finally:
            # Decrement active connections
            ACTIVE_CONNECTIONS.dec()


class RequestSizeMiddleware(BaseHTTPMiddleware):
    """Middleware for limiting request size."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.max_size = settings.MAX_REQUEST_SIZE
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Check content length
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size:
                    logger.warning(
                        "Request too large",
                        content_length=size,
                        max_size=self.max_size,
                        client_ip=request.client.host if request.client else None,
                    )
                    
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request entity too large"}
                    )
            except ValueError:
                pass  # Invalid content-length header, let it through
        
        return await call_next(request)


class TimeoutMiddleware(BaseHTTPMiddleware):
    """Middleware for request timeout handling."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.timeout = settings.REQUEST_TIMEOUT
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        import asyncio
        
        try:
            # Set timeout for request processing
            response = await asyncio.wait_for(
                call_next(request),
                timeout=self.timeout
            )
            return response
            
        except asyncio.TimeoutError:
            logger.error(
                "Request timeout",
                timeout=self.timeout,
                path=request.url.path,
                method=request.method,
            )
            
            return JSONResponse(
                status_code=504,
                content={"detail": "Request timeout"}
            )
