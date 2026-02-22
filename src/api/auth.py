"""Authentication and authorization routes"""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from ..models.database import get_db
from ..services.auth_service import AuthService
from ..services.data_sync_service import DataSyncService
from ..utils.logger import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/", response_class=HTMLResponse)
async def auth_page():
    """
    Landing page for TikTok authorization

    Returns:
        HTML page with authorization button
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>TikTok Ads Authorization</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }
            .container {
                text-align: center;
                background: white;
                padding: 50px;
                border-radius: 10px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.2);
            }
            h1 {
                color: #333;
                margin-bottom: 30px;
            }
            .btn {
                display: inline-block;
                padding: 15px 30px;
                background-color: #fe2c55;
                color: white;
                text-decoration: none;
                border-radius: 5px;
                font-size: 18px;
                font-weight: bold;
                transition: background-color 0.3s;
            }
            .btn:hover {
                background-color: #d91d45;
            }
            .info {
                margin-top: 20px;
                color: #666;
                font-size: 14px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>TikTok Ads Data Sync System</h1>
            <p>Click the button below to authorize access to your TikTok Ads account</p>
            <a href="/auth/login" class="btn">Authorize TikTok Ads</a>
            <div class="info">
                <p>This will redirect you to TikTok's authorization page</p>
                <p>After authorization, your account data will be synced automatically</p>
            </div>
        </div>
    </body>
    </html>
    """
    return html_content


@router.get("/login")
async def login(db: Session = Depends(get_db)):
    """
    Redirect to TikTok OAuth authorization page

    Args:
        db: Database session

    Returns:
        Redirect to TikTok authorization URL
    """
    try:
        auth_service = AuthService(db)
        auth_url = auth_service.get_authorization_url(state="tiktok_ads_sync")

        logger.info("Redirecting to TikTok authorization page")
        return RedirectResponse(url=auth_url)

    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to initiate authorization: {str(e)}")


@router.get("/callback", response_class=HTMLResponse)
async def callback(
    auth_code: str = Query(..., alias="auth_code"),
    state: str = Query(None),
    db: Session = Depends(get_db)
):
    """
    Handle OAuth callback from TikTok

    Args:
        auth_code: Authorization code from TikTok
        state: State parameter
        db: Database session

    Returns:
        HTML page showing authorization result
    """
    try:
        logger.info(f"Received OAuth callback with auth_code")

        # Exchange code for tokens and save to database
        auth_service = AuthService(db)
        result = auth_service.handle_callback(auth_code)

        # Get advertiser IDs
        advertiser_ids = result.get('advertiser_ids', [])

        # Sync advertiser information
        if advertiser_ids:
            access_token = auth_service.get_active_token()
            if access_token:
                sync_service = DataSyncService(db, access_token.access_token)
                sync_result = sync_service.sync_advertiser_info(advertiser_ids)
                logger.info(f"Synced {sync_result['synced_count']} advertisers")

        # Return success page with auto-redirect to advertiser management
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Successful</title>
            <meta http-equiv="refresh" content="2;url=/accounts/">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    text-align: center;
                    background: white;
                    padding: 50px;
                    border-radius: 10px;
                    box-shadow: 0 10px 25px rgba(0,0,0,0.2);
                    max-width: 600px;
                }}
                h1 {{
                    color: #27ae60;
                    margin-bottom: 20px;
                }}
                .info {{
                    margin: 20px 0;
                    text-align: left;
                }}
                .info p {{
                    margin: 10px 0;
                    color: #555;
                }}
                .advertiser-list {{
                    background: #f8f9fa;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 15px 0;
                    max-height: 200px;
                    overflow-y: auto;
                }}
                .redirect-notice {{
                    margin-top: 30px;
                    padding: 15px;
                    background: #e8f4f8;
                    border-left: 4px solid #3498db;
                    border-radius: 4px;
                    color: #2c3e50;
                }}
                .spinner {{
                    display: inline-block;
                    width: 20px;
                    height: 20px;
                    border: 3px solid rgba(52, 152, 219, 0.3);
                    border-radius: 50%;
                    border-top-color: #3498db;
                    animation: spin 1s ease-in-out infinite;
                }}
                @keyframes spin {{
                    to {{ transform: rotate(360deg); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>✓ Authorization Successful!</h1>
                <div class="info">
                    <p><strong>Authorized Advertisers:</strong></p>
                    <div class="advertiser-list">
                        {', '.join(advertiser_ids)}
                    </div>
                    <p><strong>Total:</strong> {len(advertiser_ids)} advertiser(s)</p>
                    <p><strong>Expires At:</strong> {result.get('expires_at')}</p>
                </div>
                <div class="redirect-notice">
                    <div class="spinner"></div>
                    Redirecting to Advertiser Management...
                </div>
            </div>
        </body>
        </html>
        """
        return html_content

    except Exception as e:
        logger.error(f"Callback error: {e}")

        # Return error page
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Failed</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    text-align: center;
                    background: white;
                    padding: 50px;
                    border-radius: 10px;
                    box-shadow: 0 10px 25px rgba(0,0,0,0.2);
                }}
                h1 {{
                    color: #e74c3c;
                    margin-bottom: 20px;
                }}
                .error {{
                    color: #c0392b;
                    background: #fadbd8;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .btn {{
                    display: inline-block;
                    margin-top: 20px;
                    padding: 10px 20px;
                    background-color: #3498db;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>✗ Authorization Failed</h1>
                <div class="error">
                    <p>{str(e)}</p>
                </div>
                <p>Please try again or contact support if the problem persists.</p>
                <a href="/auth/" class="btn">Try Again</a>
            </div>
        </body>
        </html>
        """
        return html_content
