"""Performance data routes"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
from ..models.database import get_db
from ..services.auth_service import AuthService
from ..services.performance_service import PerformanceService
from ..tasks.sync_tasks import sync_performance_data
from ..utils.logger import logger

router = APIRouter(prefix="/performance", tags=["Performance Data"])


class PerformanceRequest(BaseModel):
    """Request model for performance data sync"""
    advertiser_id: str = Field(..., description="Advertiser ID")
    start_datetime: str = Field(..., description="Start datetime (YYYY-MM-DD HH:00:00)")
    end_datetime: str = Field(..., description="End datetime (YYYY-MM-DD HH:00:00)")

    @validator('start_datetime', 'end_datetime')
    def validate_datetime_format(cls, v):
        """Validate datetime format"""
        try:
            datetime.strptime(v, '%Y-%m-%d %H:00:00')
            return v
        except ValueError:
            raise ValueError('Datetime must be in format YYYY-MM-DD HH:00:00')

    @validator('end_datetime')
    def validate_time_range(cls, v, values):
        """Validate time range does not exceed 12 hours"""
        if 'start_datetime' in values:
            start = datetime.strptime(values['start_datetime'], '%Y-%m-%d %H:00:00')
            end = datetime.strptime(v, '%Y-%m-%d %H:00:00')
            hours_diff = (end - start).total_seconds() / 3600

            if hours_diff > 12:
                raise ValueError('Time range cannot exceed 12 hours')
            if hours_diff <= 0:
                raise ValueError('End datetime must be after start datetime')

        return v


class PerformanceResponse(BaseModel):
    """Response model for performance operations"""
    success: bool
    message: str
    task_id: Optional[str] = None
    result: Optional[dict] = None


@router.post("/sync", response_model=PerformanceResponse)
async def trigger_performance_sync(
    request: PerformanceRequest,
    db: Session = Depends(get_db)
):
    """
    Trigger performance data sync (async via Celery)

    Fetches hourly performance data for the specified time range.
    Maximum time range is 12 hours.

    Args:
        request: Performance sync request
        db: Database session

    Returns:
        Task information including task_id for status tracking
    """
    try:
        # Verify access token exists
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(request.advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {request.advertiser_id}"
            )

        # Trigger async task
        task = sync_performance_data.apply_async(
            args=[
                request.advertiser_id,
                request.start_datetime,
                request.end_datetime
            ]
        )

        logger.info(
            f"Triggered performance sync task {task.id} for {request.advertiser_id} "
            f"from {request.start_datetime} to {request.end_datetime}"
        )

        return PerformanceResponse(
            success=True,
            message=f"Performance sync task started for advertiser {request.advertiser_id}",
            task_id=task.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to trigger performance sync: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync/immediate", response_model=PerformanceResponse)
async def sync_performance_immediate(
    request: PerformanceRequest,
    db: Session = Depends(get_db)
):
    """
    Sync performance data immediately (synchronous)

    Args:
        request: Performance sync request
        db: Database session

    Returns:
        Sync result
    """
    try:
        # Get access token
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(request.advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {request.advertiser_id}"
            )

        # Sync performance data
        perf_service = PerformanceService(db, access_token)
        result = perf_service.sync_hourly_performance(
            advertiser_id=request.advertiser_id,
            start_datetime=request.start_datetime,
            end_datetime=request.end_datetime
        )

        return PerformanceResponse(
            success=True,
            message=f"Performance data synced for advertiser {request.advertiser_id}",
            result=result
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Immediate performance sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary/{advertiser_id}")
async def get_performance_summary(
    advertiser_id: str,
    start_date: str = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Get performance summary for an advertiser

    Args:
        advertiser_id: Advertiser ID
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        db: Database session

    Returns:
        Performance summary with aggregated metrics
    """
    try:
        # Validate date format
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

        # Get access token (just to verify advertiser exists)
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        # Get performance summary
        perf_service = PerformanceService(db, access_token)
        summary = perf_service.get_performance_summary(
            advertiser_id=advertiser_id,
            start_date=start_date,
            end_date=end_date
        )

        return {
            'success': True,
            'summary': summary
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get performance summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
