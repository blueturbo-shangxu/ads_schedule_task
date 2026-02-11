"""Configuration loader and manager"""
import os
import yaml
from pathlib import Path
from typing import Any, Dict


class Config:
    """Configuration manager"""

    def __init__(self, config_path: str = None):
        """
        Initialize configuration

        Args:
            config_path: Path to config file, default is conf/config.yaml
        """
        if config_path is None:
            # Get project root directory
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "conf" / "config.yaml"

        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
        except Exception as e:
            raise RuntimeError(f"Failed to load config from {self.config_path}: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key (supports dot notation)

        Args:
            key: Configuration key (e.g., 'database.host')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value

    @property
    def app(self) -> Dict[str, Any]:
        """Get app configuration"""
        return self._config.get('app', {})

    @property
    def tiktok(self) -> Dict[str, Any]:
        """Get TikTok API configuration"""
        return self._config.get('tiktok', {})

    @property
    def database(self) -> Dict[str, Any]:
        """Get database configuration"""
        return self._config.get('database', {})

    @property
    def redis(self) -> Dict[str, Any]:
        """Get Redis configuration"""
        return self._config.get('redis', {})

    @property
    def celery(self) -> Dict[str, Any]:
        """Get Celery configuration"""
        return self._config.get('celery', {})

    @property
    def logging(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return self._config.get('logging', {})

    @property
    def sync(self) -> Dict[str, Any]:
        """Get sync configuration"""
        return self._config.get('sync', {})


# Global config instance
config = Config()
