#!/usr/bin/env python
"""
启动脚本 - 禁用热重载(适用于WSL/mounted filesystem)

直接运行: python run.py
"""
import uvicorn

if __name__ == "__main__":
    print("Starting TikTok Ads Data Sync System...")
    print("Hot reload is disabled for WSL compatibility")

    uvicorn.run(
        "src.app:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )
