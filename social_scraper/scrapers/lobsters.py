"""Lobsters scraper using the public JSON API."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from ..models import Post
from .base import BaseScraper

logger = logging.getLogger(__name__)


class LobstersScraper(BaseScraper):
    """Scrape Lobste.rs via public JSON endpoints."""

    PLATFORM = "lobsters"
    BASE_URL = "https://lobste.rs"
    RATE_LIMIT_DELAY = 1.5

    def search(self, keyword: str, limit: int = 25) -> list[Post]:
        """Search Lobsters (search via page scraping + JSON hottest with filter)."""
        # Lobsters doesn't have a search API, so we fetch recent and filter
        posts = []
        try:
            pages_needed = max(1, (limit // 25) + 1)
            all_posts = []

            for page in range(1, pages_needed + 1):
                url = f"{self.BASE_URL}/newest/page/{page}.json"
                resp = self._get(url)
                items = resp.json()

                for item in items:
                    post = self._parse_item(item)
                    if post and self.validate_post(post):
                        all_posts.append(post)

            # Filter by keyword in title or description
            keyword_lower = keyword.lower()
            for post in all_posts:
                if keyword_lower in post.title.lower() or keyword_lower in post.content.lower():
                    posts.append(post)
                    if len(posts) >= limit:
                        break

            # If keyword filtering yields too few, also include tag matches
            if len(posts) < limit:
                for post in all_posts:
                    if post not in posts and any(keyword_lower in t.lower() for t in post.tags):
                        posts.append(post)
                        if len(posts) >= limit:
                            break

        except Exception as e:
            logger.error(f"Lobsters search error for '{keyword}': {e}")

        return posts[:limit]

    def fetch_trending(self, limit: int = 25) -> list[Post]:
        """Fetch hottest stories from Lobsters."""
        posts = []
        try:
            url = f"{self.BASE_URL}/hottest.json"
            resp = self._get(url)
            items = resp.json()

            for item in items:
                post = self._parse_item(item)
                if post and self.validate_post(post):
                    posts.append(post)

        except Exception as e:
            logger.error(f"Lobsters trending error: {e}")

        return posts[:limit]

    def _parse_item(self, item: dict) -> Optional[Post]:
        """Parse a Lobsters JSON item."""
        try:
            created = item.get("created_at", "")
            try:
                timestamp = datetime.fromisoformat(created.replace("Z", "+00:00")).replace(tzinfo=None)
            except (ValueError, AttributeError):
                timestamp = datetime.utcnow()

            tags = item.get("tags", [])
            submitter = item.get("submitter_user", {})
            author = submitter.get("username", "") if isinstance(submitter, dict) else str(submitter)

            return Post(
                platform=self.PLATFORM,
                post_id=item.get("short_id", ""),
                title=(item.get("title", "") or "").strip(),
                content=(item.get("description", "") or "").strip()[:2000],
                author=author,
                url=item.get("url", "") or item.get("comments_url", ""),
                timestamp=timestamp,
                score=item.get("score", 0) or 0,
                num_comments=item.get("comment_count", 0) or 0,
                tags=tags if isinstance(tags, list) else [],
                metadata={
                    "comments_url": item.get("comments_url", ""),
                    "short_id_url": item.get("short_id_url", ""),
                },
            )
        except Exception as e:
            logger.warning(f"Failed to parse Lobsters item: {e}")
            return None
