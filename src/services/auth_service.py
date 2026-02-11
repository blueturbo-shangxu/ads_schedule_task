"""OAuth authorization service"""
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from ..models.models import AuthToken
from ..services.tiktok_client import TikTokAPIClient
from ..utils.logger import logger
from ..utils.config import config

class AuthService:
    """OAuth authorization service"""

    def __init__(self, db_session: Session):
        """
        Initialize auth service

        Args:
            db_session: Database session
        """
        self.db = db_session
        self.client = TikTokAPIClient()

    def get_authorization_url(self, state: str = None) -> str:
        """
        Get OAuth authorization URL

        Args:
            state: State parameter for security

        Returns:
            Authorization URL
        """
        app_id = config.tiktok['app_id']
        redirect_uri = config.tiktok['redirect_uri']

        return self.client.get_oauth_url(app_id, redirect_uri, state)

    def handle_callback(self, auth_code: str) -> Dict[str, Any]:
        """
        Handle OAuth callback and save tokens with user information

        Args:
            auth_code: Authorization code from callback

        Returns:
            Token information

        Raises:
            Exception: If token exchange or save fails
        """
        try:
            # Exchange code for tokens
            token_data = self.client.exchange_token(auth_code)

            # Extract token information
            access_token = token_data.get('access_token')
            refresh_token = token_data.get('refresh_token')
            advertiser_ids = token_data.get('advertiser_ids', [])
            scope = token_data.get('scope', [])
            expires_in = token_data.get('expires_in')

            # Calculate expiration time
            if expires_in:
                expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
            else:
                expires_at = None

            # Get user information using the new access token
            api_client = TikTokAPIClient(access_token=access_token)
            user_info = api_client.get_user_info()

            logger.info(f"User info retrieved: {user_info.get('display_name')} ({user_info.get('core_user_id')})")

            # Prepare user data
            user_id = user_info.get('core_user_id')
            display_name = user_info.get('display_name')
            email = user_info.get('email')
            user_create_time_str = user_info.get('create_time')
            user_avatar_url = user_info.get('avatar_url')

            # Parse user create time
            user_create_time = None
            if user_create_time_str:
                try:
                    # TikTok API typically returns Unix timestamp
                    if isinstance(user_create_time_str, int):
                        user_create_time = datetime.fromtimestamp(user_create_time_str, tz=timezone.utc)
                    else:
                        # Handle string format if needed
                        user_create_time = datetime.fromisoformat(str(user_create_time_str).replace('Z', '+00:00'))
                except Exception as e:
                    logger.warning(f"Failed to parse user_create_time: {e}")

            app_id = config.tiktok['app_id']

            # Check if user already exists
            existing_token = None
            if user_id:
                existing_token = self.db.query(AuthToken).filter(
                    AuthToken.user_id == user_id
                ).first()

            if existing_token:
                # Update existing token record
                logger.info(f"Updating existing token for user_id: {user_id}")
                existing_token.app_id = app_id
                existing_token.access_token = access_token
                existing_token.refresh_token = refresh_token
                existing_token.advertiser_ids = advertiser_ids
                existing_token.scope = scope
                existing_token.expires_at = expires_at
                existing_token.display_name = display_name
                existing_token.email = email
                existing_token.user_create_time = user_create_time
                existing_token.user_avatar_url = user_avatar_url
                existing_token.is_active = True
                existing_token.updated_at = datetime.now(timezone.utc)
            else:
                # Create new token record
                logger.info(f"Creating new token for user_id: {user_id}")
                auth_token = AuthToken(
                    app_id=app_id,
                    access_token=access_token,
                    refresh_token=refresh_token,
                    advertiser_ids=advertiser_ids,
                    scope=scope,
                    expires_at=expires_at,
                    user_id=user_id,
                    display_name=display_name,
                    email=email,
                    user_create_time=user_create_time,
                    user_avatar_url=user_avatar_url,
                    is_active=True
                )
                self.db.add(auth_token)

            self.db.commit()

            logger.info(
                f"Authorization saved for user {display_name} ({user_id}): "
                f"{len(advertiser_ids)} advertisers"
            )

            return {
                'success': True,
                'user_id': user_id,
                'display_name': display_name,
                'email': email,
                'advertiser_ids': advertiser_ids,
                'expires_at': expires_at
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Authorization callback failed: {e}")
            raise

    def get_active_token(self, advertiser_id: str = None) -> Optional[AuthToken]:
        """
        Get active access token

        Args:
            advertiser_id: Optional advertiser ID to filter

        Returns:
            Active token record or None
        """
        query = self.db.query(AuthToken).filter(
            AuthToken.is_active == True,
            # AuthToken.expires_at > datetime.utcnow()
        )

        if advertiser_id:
            # Check if advertiser_id is in the advertiser_ids JSON array
            # 使用 cast 将字符串转为 JSONB 数组格式进行查询
            from sqlalchemy import cast
            from sqlalchemy.dialects.postgresql import JSONB
            query = query.filter(
                AuthToken.advertiser_ids.contains(cast([advertiser_id], JSONB))
            )

        return query.order_by(AuthToken.created_at.desc()).first()

    def get_access_token_for_advertiser(self, advertiser_id: str) -> Optional[str]:
        """
        Get access token for specific advertiser

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Access token string or None
        """
        token = self.get_active_token(advertiser_id)
        if token:
            return token.access_token
        return None

    def refresh_token(self, token_id: int) -> bool:
        """
        Refresh access token (placeholder for future implementation)

        Args:
            token_id: Token record ID

        Returns:
            True if successful, False otherwise
        """
        # TikTok refresh token implementation would go here
        # For now, just log that this needs to be implemented
        logger.warning("Token refresh not yet implemented")
        return False
