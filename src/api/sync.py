"""Data synchronization routes"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from ..models.database import get_db
from ..services.auth_service import AuthService
from ..services.data_sync_service import DataSyncService
from ..tasks.sync_tasks import sync_advertiser_data
from ..utils.logger import logger

router = APIRouter(prefix="/sync", tags=["Data Synchronization"])


class SyncRequest(BaseModel):
    """Request model for manual sync"""
    advertiser_id: str = Field(..., description="Advertiser ID to sync")


class SyncResponse(BaseModel):
    """Response model for sync operations"""
    success: bool
    message: str
    task_id: Optional[str] = None
    result: Optional[dict] = None


@router.post("/advertiser", response_model=SyncResponse)
async def trigger_advertiser_sync(
    request: SyncRequest,
    db: Session = Depends(get_db)
):
    """
    Trigger manual sync for an advertiser (async via Celery)

    This endpoint will:
    1. Sync advertiser information
    2. Sync all campaigns
    3. Sync all ad groups
    4. Sync all ads

    Args:
        request: Sync request with advertiser_id
        db: Database session

    Returns:
        Task information including task_id for status tracking
    """
    try:
        advertiser_id = request.advertiser_id

        # Verify access token exists
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        # Trigger async task
        task = sync_advertiser_data.apply_async(args=[advertiser_id])

        logger.info(f"Triggered advertiser sync task {task.id} for {advertiser_id}")

        return SyncResponse(
            success=True,
            message=f"Sync task started for advertiser {advertiser_id}",
            task_id=task.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to trigger advertiser sync: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/advertiser/immediate", response_model=SyncResponse)
async def sync_advertiser_immediate(
    request: SyncRequest,
    db: Session = Depends(get_db)
):
    """
    Sync advertiser data immediately (synchronous, not recommended for large datasets)

    Args:
        request: Sync request with advertiser_id
        db: Database session

    Returns:
        Sync result
    """
    try:
        advertiser_id = request.advertiser_id

        # Get access token
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        # Sync advertiser info
        sync_service = DataSyncService(db, access_token)
        advertiser_result = sync_service.sync_advertiser_info([advertiser_id])

        # Sync all data
        sync_result = sync_service.sync_all_for_advertiser(advertiser_id)

        return SyncResponse(
            success=True,
            message=f"Successfully synced data for advertiser {advertiser_id}",
            result={
                'advertiser_info': advertiser_result,
                'sync_result': sync_result
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Immediate sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns/{advertiser_id}")
async def sync_campaigns(
    advertiser_id: str,
    db: Session = Depends(get_db)
):
    """
    Sync campaigns for a specific advertiser

    Args:
        advertiser_id: Advertiser ID
        db: Database session

    Returns:
        Sync result
    """
    try:
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        sync_service = DataSyncService(db, access_token)
        result = sync_service.sync_campaigns(advertiser_id)

        return {
            'success': True,
            'advertiser_id': advertiser_id,
            'result': result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Campaign sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/adgroups/{advertiser_id}")
async def sync_adgroups(
    advertiser_id: str,
    db: Session = Depends(get_db)
):
    """
    Sync ad groups for a specific advertiser

    Args:
        advertiser_id: Advertiser ID
        db: Database session

    Returns:
        Sync result
    """
    try:
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        sync_service = DataSyncService(db, access_token)
        result = sync_service.sync_adgroups(advertiser_id)

        return {
            'success': True,
            'advertiser_id': advertiser_id,
            'result': result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ad group sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ads/{advertiser_id}")
async def sync_ads(
    advertiser_id: str,
    db: Session = Depends(get_db)
):
    """
    Sync ads for a specific advertiser

    Args:
        advertiser_id: Advertiser ID
        db: Database session

    Returns:
        Sync result
    """
    try:
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        sync_service = DataSyncService(db, access_token)
        result = sync_service.sync_ads(advertiser_id)

        return {
            'success': True,
            'advertiser_id': advertiser_id,
            'result': result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ad sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/creatives/{advertiser_id}")
async def sync_creatives(
    advertiser_id: str,
    db: Session = Depends(get_db)
):
    """
    Sync creatives/assets for a specific advertiser

    Args:
        advertiser_id: Advertiser ID
        db: Database session

    Returns:
        Sync result
    """
    try:
        auth_service = AuthService(db)
        access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

        if not access_token:
            raise HTTPException(
                status_code=404,
                detail=f"No active authorization found for advertiser {advertiser_id}"
            )

        sync_service = DataSyncService(db, access_token)
        result = sync_service.sync_creatives(advertiser_id)

        return {
            'success': True,
            'advertiser_id': advertiser_id,
            'result': result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Creative sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
