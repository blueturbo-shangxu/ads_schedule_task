"""Advertiser management routes"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ..models.database import get_db
from ..models.models import Advertiser
from ..utils.logger import logger

router = APIRouter(prefix="/accounts", tags=["Accounts Management"])


class AdvertiserResponse(BaseModel):
    """Advertiser response model"""
    id: int
    advertiser_id: str
    advertiser_name: Optional[str]
    currency: Optional[str]
    timezone: Optional[str]
    status: Optional[str]
    sync_enabled: bool
    account_create_time: Optional[str]
    account_approved_time: Optional[str]

    class Config:
        from_attributes = True


class UpdateSyncStatusRequest(BaseModel):
    """Request model for updating sync status"""
    sync_enabled: bool


@router.get("/", response_class=HTMLResponse)
async def advertiser_management_page():
    """
    Advertiser management page

    Returns:
        HTML page for managing advertisers
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>TikTok Ads - Advertiser Management</title>
        <meta charset="UTF-8">
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }

            .container {
                max-width: 1200px;
                margin: 0 auto;
                background: white;
                border-radius: 12px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                overflow: hidden;
            }

            .header {
                background: linear-gradient(135deg, #fe2c55 0%, #ff6b6b 100%);
                color: white;
                padding: 30px;
                text-align: center;
            }

            .header h1 {
                font-size: 28px;
                margin-bottom: 8px;
            }

            .header p {
                opacity: 0.9;
                font-size: 14px;
            }

            .content {
                padding: 30px;
            }

            .toolbar {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 24px;
                padding-bottom: 20px;
                border-bottom: 2px solid #f0f0f0;
            }

            .stats {
                display: flex;
                gap: 30px;
            }

            .stat-item {
                display: flex;
                flex-direction: column;
            }

            .stat-label {
                font-size: 12px;
                color: #888;
                margin-bottom: 4px;
            }

            .stat-value {
                font-size: 24px;
                font-weight: bold;
                color: #333;
            }

            .stat-value.enabled {
                color: #27ae60;
            }

            .stat-value.disabled {
                color: #e74c3c;
            }

            .refresh-btn {
                padding: 10px 20px;
                background: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                cursor: pointer;
                font-size: 14px;
                transition: background 0.3s;
            }

            .refresh-btn:hover {
                background: #2980b9;
            }

            .loading {
                text-align: center;
                padding: 60px;
                color: #888;
                font-size: 16px;
            }

            .error {
                background: #fadbd8;
                color: #c0392b;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
                margin: 20px 0;
            }

            .advertiser-list {
                display: grid;
                gap: 16px;
            }

            .advertiser-card {
                background: #f8f9fa;
                border: 2px solid #e9ecef;
                border-radius: 8px;
                padding: 20px;
                transition: all 0.3s;
                position: relative;
            }

            .advertiser-card:hover {
                border-color: #3498db;
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            }

            .advertiser-card.sync-enabled {
                border-left: 4px solid #27ae60;
            }

            .advertiser-card.sync-disabled {
                border-left: 4px solid #e74c3c;
                opacity: 0.7;
            }

            .card-header {
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                margin-bottom: 16px;
            }

            .advertiser-info {
                flex: 1;
            }

            .advertiser-name {
                font-size: 18px;
                font-weight: bold;
                color: #2c3e50;
                margin-bottom: 4px;
            }

            .advertiser-id {
                font-size: 13px;
                color: #7f8c8d;
                font-family: 'Courier New', monospace;
            }

            .sync-toggle {
                display: flex;
                align-items: center;
                gap: 12px;
            }

            .toggle-label {
                font-size: 13px;
                color: #555;
                font-weight: 500;
            }

            .switch {
                position: relative;
                display: inline-block;
                width: 56px;
                height: 30px;
            }

            .switch input {
                opacity: 0;
                width: 0;
                height: 0;
            }

            .slider {
                position: absolute;
                cursor: pointer;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background-color: #ccc;
                transition: .3s;
                border-radius: 30px;
            }

            .slider:before {
                position: absolute;
                content: "";
                height: 22px;
                width: 22px;
                left: 4px;
                bottom: 4px;
                background-color: white;
                transition: .3s;
                border-radius: 50%;
            }

            input:checked + .slider {
                background-color: #27ae60;
            }

            input:checked + .slider:before {
                transform: translateX(26px);
            }

            .slider.updating {
                opacity: 0.5;
                pointer-events: none;
            }

            .card-details {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 12px;
                padding-top: 12px;
                border-top: 1px solid #dee2e6;
            }

            .detail-item {
                display: flex;
                flex-direction: column;
            }

            .detail-label {
                font-size: 11px;
                color: #888;
                text-transform: uppercase;
                letter-spacing: 0.5px;
                margin-bottom: 4px;
            }

            .detail-value {
                font-size: 14px;
                color: #333;
            }

            .status-badge {
                display: inline-block;
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: 500;
            }

            .status-badge.active {
                background: #d4edda;
                color: #155724;
            }

            .status-badge.inactive {
                background: #f8d7da;
                color: #721c24;
            }

            .empty-state {
                text-align: center;
                padding: 80px 20px;
                color: #888;
            }

            .empty-state-icon {
                font-size: 64px;
                margin-bottom: 20px;
                opacity: 0.3;
            }

            .empty-state-title {
                font-size: 20px;
                color: #555;
                margin-bottom: 8px;
            }

            .empty-state-desc {
                font-size: 14px;
                color: #888;
            }

            .toast {
                position: fixed;
                top: 20px;
                right: 20px;
                background: white;
                padding: 16px 24px;
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                display: none;
                align-items: center;
                gap: 12px;
                z-index: 1000;
                animation: slideIn 0.3s ease-out;
            }

            @keyframes slideIn {
                from {
                    transform: translateX(400px);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }

            .toast.show {
                display: flex;
            }

            .toast.success {
                border-left: 4px solid #27ae60;
            }

            .toast.error {
                border-left: 4px solid #e74c3c;
            }

            .toast-icon {
                font-size: 20px;
            }

            .toast-message {
                font-size: 14px;
                color: #333;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📊 Advertiser Management</h1>
                <p>Manage your TikTok Ads accounts and sync settings</p>
            </div>

            <div class="content">
                <div class="toolbar">
                    <div class="stats">
                        <div class="stat-item">
                            <div class="stat-label">Total Accounts</div>
                            <div class="stat-value" id="total-count">-</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Sync Enabled</div>
                            <div class="stat-value enabled" id="enabled-count">-</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Sync Disabled</div>
                            <div class="stat-value disabled" id="disabled-count">-</div>
                        </div>
                    </div>
                    <button class="refresh-btn" onclick="loadAdvertisers()">🔄 Refresh</button>
                </div>

                <div id="loading" class="loading">
                    Loading advertisers...
                </div>

                <div id="error" class="error" style="display: none;"></div>

                <div id="advertiser-list" class="advertiser-list"></div>
            </div>
        </div>

        <div id="toast" class="toast">
            <div class="toast-icon" id="toast-icon"></div>
            <div class="toast-message" id="toast-message"></div>
        </div>

        <script>
            let advertisers = [];

            // Load advertisers on page load
            document.addEventListener('DOMContentLoaded', function() {
                loadAdvertisers();
            });

            // Load advertisers from API
            async function loadAdvertisers() {
                const loadingEl = document.getElementById('loading');
                const errorEl = document.getElementById('error');
                const listEl = document.getElementById('advertiser-list');

                loadingEl.style.display = 'block';
                errorEl.style.display = 'none';
                listEl.innerHTML = '';

                try {
                    const response = await fetch('/accounts/list');

                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }

                    advertisers = await response.json();
                    loadingEl.style.display = 'none';

                    if (advertisers.length === 0) {
                        showEmptyState();
                    } else {
                        renderAdvertisers();
                    }

                    updateStats();
                } catch (error) {
                    console.error('Error loading advertisers:', error);
                    loadingEl.style.display = 'none';
                    errorEl.textContent = `Failed to load advertisers: ${error.message}`;
                    errorEl.style.display = 'block';
                }
            }

            // Show empty state
            function showEmptyState() {
                const listEl = document.getElementById('advertiser-list');
                listEl.innerHTML = `
                    <div class="empty-state">
                        <div class="empty-state-icon">📭</div>
                        <div class="empty-state-title">No Advertisers Found</div>
                        <div class="empty-state-desc">Please authorize your TikTok Ads account first</div>
                    </div>
                `;
            }

            // Render advertisers list
            function renderAdvertisers() {
                const listEl = document.getElementById('advertiser-list');

                listEl.innerHTML = advertisers.map(advertiser => `
                    <div class="advertiser-card ${advertiser.sync_enabled ? 'sync-enabled' : 'sync-disabled'}">
                        <div class="card-header">
                            <div class="advertiser-info">
                                <div class="advertiser-name">
                                    ${advertiser.advertiser_name || 'Unnamed Advertiser'}
                                </div>
                                <div class="advertiser-id">
                                    ID: ${advertiser.advertiser_id}
                                </div>
                            </div>
                            <div class="sync-toggle">
                                <span class="toggle-label">Sync ${advertiser.sync_enabled ? 'ON' : 'OFF'}</span>
                                <label class="switch">
                                    <input type="checkbox"
                                           ${advertiser.sync_enabled ? 'checked' : ''}
                                           onchange="toggleSync('${advertiser.advertiser_id}', this.checked)"
                                           id="toggle-${advertiser.advertiser_id}">
                                    <span class="slider" id="slider-${advertiser.advertiser_id}"></span>
                                </label>
                            </div>
                        </div>
                        <div class="card-details">
                            <div class="detail-item">
                                <div class="detail-label">Status</div>
                                <div class="detail-value">
                                    <span class="status-badge ${advertiser.status === 'STATUS_ENABLE' ? 'active' : 'inactive'}">
                                        ${advertiser.status || 'Unknown'}
                                    </span>
                                </div>
                            </div>
                            <div class="detail-item">
                                <div class="detail-label">Currency</div>
                                <div class="detail-value">${advertiser.currency || '-'}</div>
                            </div>
                            <div class="detail-item">
                                <div class="detail-label">Timezone</div>
                                <div class="detail-value">${advertiser.timezone || '-'}</div>
                            </div>
                            <div class="detail-item">
                                <div class="detail-label">Created</div>
                                <div class="detail-value">${formatDate(advertiser.account_create_time)}</div>
                            </div>
                        </div>
                    </div>
                `).join('');
            }

            // Toggle sync status
            async function toggleSync(advertiserId, enabled) {
                const sliderEl = document.getElementById(`slider-${advertiserId}`);
                sliderEl.classList.add('updating');

                try {
                    const response = await fetch(`/accounts/${advertiserId}/sync`, {
                        method: 'PUT',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            sync_enabled: enabled
                        })
                    });

                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }

                    const result = await response.json();

                    // Update local data
                    const advertiser = advertisers.find(a => a.advertiser_id === advertiserId);
                    if (advertiser) {
                        advertiser.sync_enabled = enabled;
                    }

                    // Re-render the list
                    renderAdvertisers();
                    updateStats();

                    // Show success toast
                    showToast(
                        'success',
                        `Sync ${enabled ? 'enabled' : 'disabled'} for ${result.advertiser_name || advertiserId}`
                    );
                } catch (error) {
                    console.error('Error toggling sync:', error);

                    // Revert the checkbox
                    const checkboxEl = document.getElementById(`toggle-${advertiserId}`);
                    checkboxEl.checked = !enabled;

                    // Show error toast
                    showToast('error', `Failed to update sync status: ${error.message}`);
                } finally {
                    sliderEl.classList.remove('updating');
                }
            }

            // Update statistics
            function updateStats() {
                const total = advertisers.length;
                const enabled = advertisers.filter(a => a.sync_enabled).length;
                const disabled = total - enabled;

                document.getElementById('total-count').textContent = total;
                document.getElementById('enabled-count').textContent = enabled;
                document.getElementById('disabled-count').textContent = disabled;
            }

            // Show toast notification
            function showToast(type, message) {
                const toastEl = document.getElementById('toast');
                const iconEl = document.getElementById('toast-icon');
                const messageEl = document.getElementById('toast-message');

                toastEl.className = `toast show ${type}`;
                iconEl.textContent = type === 'success' ? '✓' : '✗';
                messageEl.textContent = message;

                setTimeout(() => {
                    toastEl.classList.remove('show');
                }, 3000);
            }

            // Format date
            function formatDate(dateString) {
                if (!dateString) return '-';

                try {
                    const date = new Date(dateString);
                    return date.toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric'
                    });
                } catch (e) {
                    return dateString;
                }
            }
        </script>
    </body>
    </html>
    """
    return html_content


@router.get("/list", response_model=List[AdvertiserResponse])
async def get_advertisers(db: Session = Depends(get_db)):
    """
    Get all advertisers

    Args:
        db: Database session

    Returns:
        List of advertisers
    """
    try:
        advertisers = db.query(Advertiser).order_by(Advertiser.created_at.desc()).all()

        return [
            AdvertiserResponse(
                id=adv.id,
                advertiser_id=adv.advertiser_id,
                advertiser_name=adv.advertiser_name,
                currency=adv.currency,
                timezone=adv.timezone,
                status=adv.status,
                sync_enabled=adv.sync_enabled,
                account_create_time=adv.account_create_time.isoformat() if adv.account_create_time else None,
                account_approved_time=adv.account_approved_time.isoformat() if adv.account_approved_time else None
            )
            for adv in advertisers
        ]
    except Exception as e:
        logger.error(f"Error getting advertisers: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get advertisers: {str(e)}")


@router.put("/{advertiser_id}/sync")
async def update_sync_status(
    advertiser_id: str,
    request: UpdateSyncStatusRequest,
    db: Session = Depends(get_db)
):
    """
    Update sync status for an advertiser

    Args:
        advertiser_id: Advertiser ID
        request: Update request with sync_enabled flag
        db: Database session

    Returns:
        Updated advertiser info
    """
    try:
        advertiser = db.query(Advertiser).filter(
            Advertiser.advertiser_id == advertiser_id
        ).first()

        if not advertiser:
            raise HTTPException(status_code=404, detail=f"Advertiser {advertiser_id} not found")

        # Update sync status
        advertiser.sync_enabled = request.sync_enabled
        db.commit()
        db.refresh(advertiser)

        logger.info(
            f"Updated sync status for advertiser {advertiser_id}: "
            f"sync_enabled={request.sync_enabled}"
        )

        return {
            "advertiser_id": advertiser.advertiser_id,
            "advertiser_name": advertiser.advertiser_name,
            "sync_enabled": advertiser.sync_enabled,
            "message": f"Sync {'enabled' if request.sync_enabled else 'disabled'} successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating sync status: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update sync status: {str(e)}")
