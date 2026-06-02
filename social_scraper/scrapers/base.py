"""Base scraper interface."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Optional

import requests

from ..models import Post

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all platform scrapers."""

    PLATFORM: str = ""
    BASE_URL: str = ""
    RATE_LIMIT_DELAY: float = 1.0  # seconds between requests

    def __init__(self, timeout: int = 30):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "SocialMediaScraper/1.0 (Research Project; Contact: dev@example.com)"
            }
        )
        self.timeout = timeout
        self._last_request_time = 0.0

    def _rate_limit(self):
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.RATE_LIMIT_DELAY:
            time.sleep(self.RATE_LIMIT_DELAY - elapsed)
        self._last_request_time = time.time()

    def _get(self, url: str, params: Optional[dict] = None) -> requests.Response:
        """Make a rate-limited GET request."""
        self._rate_limit()
        logger.debug(f"GET {url} params={params}")
        resp = self.session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    @abstractmethod
    def search(self, keyword: str, limit: int = 25) -> list[Post]:
        """Search for posts matching keyword."""
        ...

    @abstractmethod
    def fetch_trending(self, limit: int = 25) -> list[Post]:
        """Fetch currently trending/hot posts."""
        ...

    def validate_post(self, post: Post) -> bool:
        """Validate that a post has minimum required fields."""
        if not post.post_id or not post.title:
            return False
        if not post.platform:
            return False
        return True
