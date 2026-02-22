"""
TikTok Ads Data Sync System - Main Application

FastAPI application for syncing TikTok Ads data
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import auth, sync, performance, tasks, changelog, advertisers
from .api import test_tasks  # Test endpoints for scheduled tasks
from .utils.config import config
from .utils.logger import logger

# Create FastAPI app
app = FastAPI(
    title=config.app.get('name', 'TikTok Ads Data Sync'),
    description="API for syncing TikTok Ads data to database",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(sync.router)
app.include_router(performance.router)
app.include_router(tasks.router)
app.include_router(changelog.router)
app.include_router(advertisers.router)  # Advertiser management
app.include_router(test_tasks.router)  # Test endpoints


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "TikTok Ads Data Sync System",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "auth": "/auth",
            "accounts": "/accounts",
            "sync": "/sync",
            "performance": "/performance",
            "tasks": "/tasks",
            "changelog": "/changelog",
            "test": "/test",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "TikTok Ads Data Sync"
    }


@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("=" * 60)
    logger.info("TikTok Ads Data Sync System Starting...")
    logger.info(f"Environment: {'DEBUG' if config.app.get('debug') else 'PRODUCTION'}")
    logger.info(f"Host: {config.app.get('host')}:{config.app.get('port')}")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("TikTok Ads Data Sync System Shutting Down...")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.app:app",
        host=config.app.get('host', '0.0.0.0'),
        port=config.app.get('port', 8000),
        reload=config.app.get('debug', False),
        log_level="info"
    )
