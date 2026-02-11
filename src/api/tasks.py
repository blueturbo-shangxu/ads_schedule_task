"""Task status routes"""
from fastapi import APIRouter, HTTPException
from ..tasks.sync_tasks import get_task_status
from ..utils.logger import logger

router = APIRouter(prefix="/tasks", tags=["Task Management"])


@router.get("/{task_id}")
async def check_task_status(task_id: str):
    """
    Check status of a background task

    Args:
        task_id: Task ID returned from async endpoints

    Returns:
        Task status information
    """
    try:
        status = get_task_status(task_id)
        return status

    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(status_code=500, detail=str(e))
