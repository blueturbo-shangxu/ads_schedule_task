"""Test endpoints for scheduled tasks"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
from ..tasks.sync_tasks import (
    daily_update_advertiser_list,
    daily_sync_advertiser_data,
    daily_sync_changelog,
    hourly_sync_performance_data,
    daily_sync_performance_data,
    sync_advertiser_data,
    sync_performance_data,
    sync_changelog_task
)
from ..utils.logger import logger

router = APIRouter(prefix="/test", tags=["Testing - Scheduled Tasks"])


class TaskResponse(BaseModel):
    """Task execution response"""
    success: bool
    task_name: str
    message: str
    result: Optional[dict] = None
    error: Optional[str] = None


@router.post("/task/update-advertisers", response_model=TaskResponse)
async def test_update_advertisers():
    """
    测试任务1: 每日更新广告主列表

    模拟运行 daily_update_advertiser_list 定时任务

    ⚠️ 注意: 这会直接执行任务，请谨慎使用！
    """
    try:
        logger.info("手动触发测试: daily_update_advertiser_list")
        result = daily_update_advertiser_list()

        return TaskResponse(
            success=True,
            task_name="daily_update_advertiser_list",
            message="任务执行成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="daily_update_advertiser_list",
            message="任务执行失败",
            error=str(e)
        )


@router.post("/task/sync-data", response_model=TaskResponse)
async def test_sync_data():
    """
    测试任务2: 每日同步广告数据

    模拟运行 daily_sync_advertiser_data 定时任务
    只会同步 sync_enabled=True 的广告主

    ⚠️ 注意: 这会直接执行任务，可能需要较长时间！
    """
    try:
        logger.info("手动触发测试: daily_sync_advertiser_data")
        result = daily_sync_advertiser_data()

        return TaskResponse(
            success=True,
            task_name="daily_sync_advertiser_data",
            message="任务执行成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="daily_sync_advertiser_data",
            message="任务执行失败",
            error=str(e)
        )


@router.post("/task/sync-changelog", response_model=TaskResponse)
async def test_sync_changelog():
    """
    测试任务3: 每日同步操作日志

    模拟运行 daily_sync_changelog 定时任务
    会同步前天的数据
    只会同步 sync_enabled=True 的广告主

    ⚠️ 注意: 这会直接执行任务，可能需要较长时间！
    """
    try:
        logger.info("手动触发测试: daily_sync_changelog")
        result = daily_sync_changelog()

        return TaskResponse(
            success=True,
            task_name="daily_sync_changelog",
            message="任务执行成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="daily_sync_changelog",
            message="任务执行失败",
            error=str(e)
        )


@router.post("/task/sync-performance-hourly", response_model=TaskResponse)
async def test_sync_performance_hourly():
    """
    测试任务4: 小时级同步成效数据

    模拟运行 hourly_sync_performance_data 定时任务
    会同步最近3小时的数据
    只会同步 sync_enabled=True 的广告主

    ⚠️ 注意: 这会直接执行任务，可能需要较长时间！
    """
    try:
        logger.info("手动触发测试: hourly_sync_performance_data")
        result = hourly_sync_performance_data()

        return TaskResponse(
            success=True,
            task_name="hourly_sync_performance_data",
            message="任务执行成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="hourly_sync_performance_data",
            message="任务执行失败",
            error=str(e)
        )


@router.post("/task/sync-performance-daily", response_model=TaskResponse)
async def test_sync_performance_daily():
    """
    测试任务5: 每日同步成效数据

    模拟运行 daily_sync_performance_data 定时任务
    会同步昨天完整24小时的数据，分2次请求（每次12小时）
    只会同步 sync_enabled=True 的广告主

    ⚠️ 注意: 这会直接执行任务，可能需要较长时间！
    """
    try:
        logger.info("手动触发测试: daily_sync_performance_data")
        result = daily_sync_performance_data()

        return TaskResponse(
            success=True,
            task_name="daily_sync_performance_data",
            message="任务执行成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="daily_sync_performance_data",
            message="任务执行失败",
            error=str(e)
        )


@router.post("/task/sync-advertiser/{advertiser_id}", response_model=TaskResponse)
async def test_sync_advertiser(advertiser_id: str):
    """
    测试单个广告主数据同步（同步执行）

    Args:
        advertiser_id: 广告主ID

    Returns:
        同步结果
    """
    try:
        logger.info(f"手动触发测试: sync_advertiser_data for {advertiser_id}")

        # 使用 apply() 同步执行，而不是 apply_async()
        task = sync_advertiser_data.apply(args=[advertiser_id])
        result = task.result

        return TaskResponse(
            success=True,
            task_name="sync_advertiser_data",
            message=f"广告主 {advertiser_id} 同步成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="sync_advertiser_data",
            message=f"广告主 {advertiser_id} 同步失败",
            error=str(e)
        )


@router.post("/task/sync-performance/{advertiser_id}", response_model=TaskResponse)
async def test_sync_performance(
    advertiser_id: str,
    start_datetime: str = Query(..., description="开始时间 (YYYY-MM-DD HH:00:00)"),
    end_datetime: str = Query(..., description="结束时间 (YYYY-MM-DD HH:00:00)")
):
    """
    测试成效数据同步（同步执行）

    Args:
        advertiser_id: 广告主ID
        start_datetime: 开始时间 (格式: YYYY-MM-DD HH:00:00)
        end_datetime: 结束时间 (格式: YYYY-MM-DD HH:00:00)

    Returns:
        同步结果

    Example:
        POST /test/task/sync-performance/7344928260997824514?start_datetime=2024-01-01%2000:00:00&end_datetime=2024-01-02%2000:00:00
    """
    try:
        logger.info(
            f"手动触发测试: sync_performance_data for {advertiser_id} "
            f"from {start_datetime} to {end_datetime}"
        )

        # 使用 apply() 同步执行
        task = sync_performance_data.apply(
            args=[advertiser_id, start_datetime, end_datetime]
        )
        result = task.result

        return TaskResponse(
            success=True,
            task_name="sync_performance_data",
            message=f"广告主 {advertiser_id} 成效数据同步成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="sync_performance_data",
            message=f"广告主 {advertiser_id} 成效数据同步失败",
            error=str(e)
        )


@router.post("/task/sync-changelog/{advertiser_id}", response_model=TaskResponse)
async def test_sync_changelog_range(
    advertiser_id: str,
    start_time: str = Query(..., description="开始时间 (YYYY-MM-DD HH:MM:SS)"),
    end_time: str = Query(..., description="结束时间 (YYYY-MM-DD HH:MM:SS)")
):
    """
    测试指定时间范围的 Changelog 同步（同步执行）

    Args:
        advertiser_id: 广告主ID
        start_time: 开始时间 (格式: YYYY-MM-DD HH:MM:SS)
        end_time: 结束时间 (格式: YYYY-MM-DD HH:MM:SS)

    Returns:
        同步结果

    Example:
        POST /test/task/sync-changelog/7344928260997824514?start_time=2024-01-01%2000:00:00&end_time=2024-01-02%2000:00:00
    """
    try:
        logger.info(
            f"手动触发测试: sync_changelog_task for {advertiser_id} "
            f"from {start_time} to {end_time}"
        )

        # 使用 apply() 同步执行
        task = sync_changelog_task.apply(
            args=[advertiser_id, start_time, end_time]
        )
        result = task.result

        return TaskResponse(
            success=True,
            task_name="sync_changelog_task",
            message=f"广告主 {advertiser_id} Changelog 同步成功",
            result=result
        )
    except Exception as e:
        logger.error(f"任务执行失败: {e}")
        return TaskResponse(
            success=False,
            task_name="sync_changelog_task",
            message=f"广告主 {advertiser_id} Changelog 同步失败",
            error=str(e)
        )


@router.get("/info")
async def test_info():
    """
    获取所有可测试的定时任务列表

    Returns:
        可用的测试端点信息
    """
    return {
        "message": "TikTok Ads 定时任务测试接口",
        "available_tests": [
            {
                "name": "更新广告主列表",
                "endpoint": "POST /test/task/update-advertisers",
                "description": "测试 daily_update_advertiser_list 任务",
                "schedule": "每天 01:00"
            },
            {
                "name": "同步广告数据",
                "endpoint": "POST /test/task/sync-data",
                "description": "测试 daily_sync_advertiser_data 任务（只同步 sync_enabled=True 的广告主）",
                "schedule": "每天 02:00"
            },
            {
                "name": "同步操作日志",
                "endpoint": "POST /test/task/sync-changelog",
                "description": "测试 daily_sync_changelog 任务（同步前天的数据）",
                "schedule": "每天 00:30"
            },
            {
                "name": "小时级同步成效数据",
                "endpoint": "POST /test/task/sync-performance-hourly",
                "description": "测试 hourly_sync_performance_data 任务（每小时同步最近3小时数据，只同步 sync_enabled=True 的广告主）",
                "schedule": "每小时"
            },
            {
                "name": "每日同步成效数据",
                "endpoint": "POST /test/task/sync-performance-daily",
                "description": "测试 daily_sync_performance_data 任务（每天03:00同步昨天24小时数据，分2次请求每次12小时，只同步 sync_enabled=True 的广告主）",
                "schedule": "每天 03:00"
            },
            {
                "name": "同步单个广告主",
                "endpoint": "POST /test/task/sync-advertiser/{advertiser_id}",
                "description": "测试单个广告主的数据同步",
                "schedule": "手动触发"
            },
            {
                "name": "同步成效数据",
                "endpoint": "POST /test/task/sync-performance/{advertiser_id}",
                "description": "测试成效数据同步（需要指定时间范围）",
                "schedule": "手动触发",
                "params": ["start_datetime", "end_datetime"]
            },
            {
                "name": "同步 Changelog",
                "endpoint": "POST /test/task/sync-changelog/{advertiser_id}",
                "description": "测试指定时间范围的 Changelog 同步",
                "schedule": "手动触发",
                "params": ["start_time", "end_time"]
            }
        ],
        "warning": "⚠️ 这些是测试端点，会直接执行任务。请在测试环境中谨慎使用！"
    }
