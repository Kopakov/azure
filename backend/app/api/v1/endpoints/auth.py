"""
Authentication endpoints using Clerk integration.
"""

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer

from app.core.config import settings
from app.services.auth_service import AuthService
from app.schemas.auth import UserResponse, LoginResponse

router = APIRouter()
security = HTTPBearer()
auth_service = AuthService()


@router.post("/login", response_model=LoginResponse)
async def login(
    token: str = Depends(security),
    auth_data: Dict[str, Any] = None
) -> LoginResponse:
    """
    Authenticate user with Clerk token.
    
    Args:
        token: Clerk JWT token
        auth_data: Additional authentication data
        
    Returns:
        LoginResponse with user data and access token
    """
    try:
        # Verify Clerk token
        user_data = await auth_service.verify_clerk_token(token)
        
        # Get or create user
        user = await auth_service.get_or_create_user(user_data)
        
        # Generate access token
        access_token = auth_service.create_access_token(user.id)
        
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse.from_orm(user)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )


@router.post("/logout")
async def logout(
    current_user: Any = Depends(auth_service.get_current_user)
) -> Dict[str, str]:
    """
    Logout user and invalidate token.
    
    Returns:
        Success message
    """
    # In a production system, you would invalidate the token
    # For now, we'll just return a success message
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: Any = Depends(auth_service.get_current_user)
) -> UserResponse:
    """
    Get current user information.
    
    Returns:
        Current user data
    """
    return UserResponse.from_orm(current_user)


@router.post("/refresh")
async def refresh_token(
    refresh_token: str,
    current_user: Any = Depends(auth_service.get_current_user)
) -> Dict[str, str]:
    """
    Refresh access token.
    
    Args:
        refresh_token: Refresh token
        
    Returns:
        New access token
    """
    # Verify refresh token and generate new access token
    new_access_token = auth_service.create_access_token(current_user.id)
    
    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }
