"""
Changelog API endpoints

操作日志相关的 API 接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime, timedelta
from pydantic import BaseModel

from ..models.database import get_db
from ..models.models import Changelog, ChangelogTask, AuthToken
from ..services.changelog_service import ChangelogSyncService
from ..utils.logger import logger


router = APIRouter(prefix="/changelog", tags=["changelog"])


# ========== Request/Response Models ==========

class CreateTaskRequest(BaseModel):
    """Create changelog task request"""
    advertiser_id: str
    start_time: Optional[str] = None  # Format: "YYYY-MM-DD HH:MM:SS"
    end_time: Optional[str] = None    # Format: "YYYY-MM-DD HH:MM:SS"

    class Config:
        json_schema_extra = {
            "example": {
                "advertiser_id": "7344928260997824514",
                "start_time": "2024-01-01 00:00:00",
                "end_time": "2024-01-01 01:00:00"
            }
        }


class TaskStatusResponse(BaseModel):
    """Task status response"""
    task_id: str
    status: str
    advertiser_id: str
    start_time: str
    end_time: str
    created_at: str
    updated_at: Optional[str] = None


class SyncResultResponse(BaseModel):
    """Sync result response"""
    success: bool
    task_id: str
    total_records: int
    synced_count: int
    failed_count: int


class ChangelogResponse(BaseModel):
    """Changelog response"""
    id: int
    advertiser_id: str
    log_time: str
    log_object_type: str
    object_id: str
    object_name: str
    operator: str
    source: str
    app_id: str
    action: Optional[str] = None
    detail_name: Optional[str] = None
    before_value: Optional[str] = None
    after_value: Optional[str] = None
    activity_details_json: Optional[dict] = None
    created_at: str


# ========== Helper Functions ==========

def get_access_token(db: Session, advertiser_id: str) -> str:
    """Get access token for advertiser"""
    token_record = db.query(AuthToken).filter(
        AuthToken.advertiser_ids.contains([advertiser_id]),
        AuthToken.is_active == True
    ).first()

    if not token_record:
        raise HTTPException(
            status_code=404,
            detail=f"No active access token found for advertiser {advertiser_id}"
        )

    return token_record.access_token


# ========== API Endpoints ==========

@router.post("/sync/create", response_model=dict)
def create_sync_task(
    request: CreateTaskRequest,
    db: Session = Depends(get_db)
):
    """
    创建操作日志同步任务

    - **advertiser_id**: 广告主 ID
    - **start_time**: 开始时间（可选，默认为上一小时开始）
    - **end_time**: 结束时间（可选，默认为上一小时结束）

    返回任务 ID，可通过 task_id 查询任务状态
    """
    try:
        # Get access token
        access_token = get_access_token(db, request.advertiser_id)

        # Initialize service
        service = ChangelogSyncService(db, access_token)

        # Parse time range
        if request.start_time and request.end_time:
            start_time = datetime.strptime(request.start_time, '%Y-%m-%d %H:%M:%S')
            end_time = datetime.strptime(request.end_time, '%Y-%m-%d %H:%M:%S')
        else:
            # Default: last complete hour
            now = datetime.utcnow()
            end_time = now.replace(minute=0, second=0, microsecond=0)
            start_time = end_time - timedelta(hours=1)

        # Create task
        result = service.create_sync_task(
            advertiser_id=request.advertiser_id,
            start_time=start_time,
            end_time=end_time
        )

        return {
            "code": 0,
            "message": "Task created successfully",
            "data": result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create changelog task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sync/status/{task_id}", response_model=dict)
def get_task_status(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    查询操作日志任务状态

    - **task_id**: 任务 ID

    返回任务状态信息（PENDING, PROCESSING, SUCCESS, FAILED, SYNCED）
    """
    try:
        # Get task from database
        task = db.query(ChangelogTask).filter(
            ChangelogTask.task_id == task_id
        ).first()

        if not task:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

        # Get access token
        access_token = get_access_token(db, task.advertiser_id)

        # Initialize service
        service = ChangelogSyncService(db, access_token)

        # Check status
        result = service.check_task_status(task_id)

        return {
            "code": 0,
            "message": "OK",
            "data": result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to check task status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync/download/{task_id}", response_model=dict)
def download_and_sync(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    下载并同步操作日志到数据库

    - **task_id**: 任务 ID（必须是 SUCCESS 状态）

    返回同步结果统计
    """
    try:
        # Get task from database
        task = db.query(ChangelogTask).filter(
            ChangelogTask.task_id == task_id
        ).first()

        if not task:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

        # Get access token
        access_token = get_access_token(db, task.advertiser_id)

        # Initialize service
        service = ChangelogSyncService(db, access_token)

        # Download and sync
        result = service.download_and_sync(task_id)

        return {
            "code": 0,
            "message": "Sync completed",
            "data": result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download and sync: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{advertiser_id}", response_model=dict)
def get_changelogs(
    advertiser_id: str,
    object_type: Optional[str] = Query(None, description="Object type filter (Campaign, Ad group, Ad)"),
    object_id: Optional[str] = Query(None, description="Object ID filter"),
    operator: Optional[str] = Query(None, description="Operator email filter"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(100, ge=1, le=1000, description="Page size"),
    db: Session = Depends(get_db)
):
    """
    查询操作日志

    - **advertiser_id**: 广告主 ID
    - **object_type**: 对象类型过滤（Campaign, Ad group, Ad）
    - **object_id**: 对象 ID 过滤
    - **operator**: 操作人邮箱过滤
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **page**: 页码
    - **page_size**: 每页数量

    返回分页的操作日志列表
    """
    try:
        # Build query
        query = db.query(Changelog).filter(
            Changelog.advertiser_id == advertiser_id
        )

        # Apply filters
        if object_type:
            query = query.filter(Changelog.log_object_type == object_type)

        if object_id:
            query = query.filter(Changelog.object_id == object_id)

        if operator:
            query = query.filter(Changelog.operator.ilike(f"%{operator}%"))

        if start_date:
            start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Changelog.log_time >= start_datetime)

        if end_date:
            end_datetime = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(Changelog.log_time < end_datetime)

        # Count total
        total_count = query.count()

        # Apply pagination
        offset = (page - 1) * page_size
        changelogs = query.order_by(
            Changelog.log_time.desc()
        ).offset(offset).limit(page_size).all()

        # Format response
        results = []
        for changelog in changelogs:
            results.append({
                'id': changelog.id,
                'advertiser_id': changelog.advertiser_id,
                'log_time': changelog.log_time.isoformat(),
                'log_object_type': changelog.log_object_type,
                'object_id': changelog.object_id,
                'object_name': changelog.object_name,
                'operator': changelog.operator,
                'source': changelog.source,
                'app_id': changelog.app_id,
                'action': changelog.action,
                'detail_name': changelog.detail_name,
                'before_value': changelog.before_value,
                'after_value': changelog.after_value,
                'activity_details_json': changelog.activity_details_json,
                'created_at': changelog.created_at.isoformat()
            })

        return {
            "code": 0,
            "message": "OK",
            "data": {
                "list": results,
                "page_info": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_page": (total_count + page_size - 1) // page_size
                }
            }
        }

    except Exception as e:
        logger.error(f"Failed to query changelogs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks/{advertiser_id}", response_model=dict)
def get_tasks(
    advertiser_id: str,
    status: Optional[str] = Query(None, description="Status filter"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    查询操作日志任务列表

    - **advertiser_id**: 广告主 ID
    - **status**: 状态过滤（PENDING, PROCESSING, SUCCESS, FAILED, SYNCED）
    - **page**: 页码
    - **page_size**: 每页数量

    返回任务列表
    """
    try:
        # Build query
        query = db.query(ChangelogTask).filter(
            ChangelogTask.advertiser_id == advertiser_id
        )

        if status:
            query = query.filter(ChangelogTask.status == status)

        # Count total
        total_count = query.count()

        # Apply pagination
        offset = (page - 1) * page_size
        tasks = query.order_by(
            ChangelogTask.created_at.desc()
        ).offset(offset).limit(page_size).all()

        # Format response
        results = []
        for task in tasks:
            results.append({
                'id': task.id,
                'task_id': task.task_id,
                'advertiser_id': task.advertiser_id,
                'start_time': task.start_time.isoformat(),
                'end_time': task.end_time.isoformat(),
                'status': task.status,
                'total_records': task.total_records,
                'synced_records': task.synced_records,
                'failed_records': task.failed_records,
                'error_message': task.error_message,
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat() if task.updated_at else None,
                'completed_at': task.completed_at.isoformat() if task.completed_at else None
            })

        return {
            "code": 0,
            "message": "OK",
            "data": {
                "list": results,
                "page_info": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_page": (total_count + page_size - 1) // page_size
                }
            }
        }

    except Exception as e:
        logger.error(f"Failed to query tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))
