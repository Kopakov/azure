"""
Analysis endpoints for AI-powered document analysis.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import StreamingResponse

from app.services.auth_service import AuthService
from app.services.analysis_service import AnalysisService
from app.services.llm_service import LLMService
from app.schemas.analysis import (
    AnalysisCreate,
    AnalysisResponse,
    AnalysisUpdate,
    AnalysisListResponse
)

router = APIRouter()
auth_service = AuthService()
analysis_service = AnalysisService()
llm_service = LLMService()


@router.post("/", response_model=AnalysisResponse)
async def create_analysis(
    analysis_data: AnalysisCreate,
    background_tasks: BackgroundTasks,
    current_user: Any = Depends(auth_service.get_current_user)
) -> AnalysisResponse:
    """
    Create a new analysis request.
    
    Args:
        analysis_data: Analysis creation data
        background_tasks: Background task handler
        current_user: Current authenticated user
        
    Returns:
        Created analysis data
    """
    try:
        # Check user subscription limits
        if not await analysis_service.check_user_limits(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Analysis limit exceeded for your subscription plan"
            )
        
        # Create analysis record
        analysis = await analysis_service.create_analysis(
            user_id=current_user.id,
            analysis_data=analysis_data
        )
        
        # Start background processing
        background_tasks.add_task(
            analysis_service.process_analysis,
            analysis.id
        )
        
        return AnalysisResponse.from_orm(analysis)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create analysis"
        )


@router.get("/", response_model=AnalysisListResponse)
async def list_analyses(
    skip: int = 0,
    limit: int = 20,
    analysis_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: Any = Depends(auth_service.get_current_user)
) -> AnalysisListResponse:
    """
    List user's analyses with filtering and pagination.
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        analysis_type: Filter by analysis type
        status: Filter by status
        current_user: Current authenticated user
        
    Returns:
        List of analyses with pagination info
    """
    try:
        analyses, total = await analysis_service.list_user_analyses(
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            analysis_type=analysis_type,
            status=status
        )
        
        return AnalysisListResponse(
            analyses=[AnalysisResponse.from_orm(a) for a in analyses],
            total=total,
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve analyses"
        )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(
    analysis_id: str,
    current_user: Any = Depends(auth_service.get_current_user)
) -> AnalysisResponse:
    """
    Get specific analysis by ID.
    
    Args:
        analysis_id: Analysis ID
        current_user: Current authenticated user
        
    Returns:
        Analysis data
    """
    try:
        analysis = await analysis_service.get_analysis(
            analysis_id=analysis_id,
            user_id=current_user.id
        )
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        return AnalysisResponse.from_orm(analysis)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve analysis"
        )


@router.put("/{analysis_id}", response_model=AnalysisResponse)
async def update_analysis(
    analysis_id: str,
    analysis_update: AnalysisUpdate,
    current_user: Any = Depends(auth_service.get_current_user)
) -> AnalysisResponse:
    """
    Update analysis parameters.
    
    Args:
        analysis_id: Analysis ID
        analysis_update: Update data
        current_user: Current authenticated user
        
    Returns:
        Updated analysis data
    """
    try:
        analysis = await analysis_service.update_analysis(
            analysis_id=analysis_id,
            user_id=current_user.id,
            update_data=analysis_update
        )
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        return AnalysisResponse.from_orm(analysis)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update analysis"
        )


@router.delete("/{analysis_id}")
async def delete_analysis(
    analysis_id: str,
    current_user: Any = Depends(auth_service.get_current_user)
) -> Dict[str, str]:
    """
    Delete analysis.
    
    Args:
        analysis_id: Analysis ID
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    try:
        success = await analysis_service.delete_analysis(
            analysis_id=analysis_id,
            user_id=current_user.id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        return {"message": "Analysis deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete analysis"
        )


@router.post("/{analysis_id}/retry")
async def retry_analysis(
    analysis_id: str,
    background_tasks: BackgroundTasks,
    current_user: Any = Depends(auth_service.get_current_user)
) -> Dict[str, str]:
    """
    Retry failed analysis.
    
    Args:
        analysis_id: Analysis ID
        background_tasks: Background task handler
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    try:
        analysis = await analysis_service.get_analysis(
            analysis_id=analysis_id,
            user_id=current_user.id
        )
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        if not analysis.can_retry:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Analysis cannot be retried"
            )
        
        # Reset analysis status
        await analysis_service.reset_analysis_for_retry(analysis_id)
        
        # Start background processing
        background_tasks.add_task(
            analysis_service.process_analysis,
            analysis_id
        )
        
        return {"message": "Analysis retry initiated"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retry analysis"
        )


@router.get("/{analysis_id}/stream")
async def stream_analysis_result(
    analysis_id: str,
    current_user: Any = Depends(auth_service.get_current_user)
) -> StreamingResponse:
    """
    Stream analysis results in real-time.
    
    Args:
        analysis_id: Analysis ID
        current_user: Current authenticated user
        
    Returns:
        Streaming response with analysis results
    """
    try:
        analysis = await analysis_service.get_analysis(
            analysis_id=analysis_id,
            user_id=current_user.id
        )
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        # Create streaming generator
        async def generate_stream():
            while analysis.status == "processing":
                yield f"data: {analysis.to_dict()}\n\n"
                await asyncio.sleep(1)  # Poll every second
            
            # Send final result
            yield f"data: {analysis.to_dict()}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stream analysis"
        )
