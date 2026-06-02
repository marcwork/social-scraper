"""Hacker News scraper using the official Firebase API."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from ..models import Post
from .base import BaseScraper

logger = logging.getLogger(__name__)


class HackerNewsScraper(BaseScraper):
    """Scrape Hacker News via the official API."""

    PLATFORM = "hackernews"
    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    RATE_LIMIT_DELAY = 0.5  # HN API is more generous

    # Also use the Algolia search API for keyword search
    SEARCH_URL = "https://hn.algolia.com/api/v1"

    def search(self, keyword: str, limit: int = 25) -> list[Post]:
        """Search HN via Algolia API."""
        posts = []
        try:
            url = f"{self.SEARCH_URL}/search"
            params = {
                "query": keyword,
                "tags": "story",
                "hitsPerPage": min(limit, 50),
            }
            resp = self._get(url, params)
            data = resp.json()

            for hit in data.get("hits", []):
                post = self._parse_algolia_hit(hit)
                if post and self.validate_post(post):
                    posts.append(post)

        except Exception as e:
            logger.error(f"HN search error for '{keyword}': {e}")

        return posts[:limit]

    def fetch_trending(self, limit: int = 25) -> list[Post]:
        """Fetch top stories from Hacker News."""
        posts = []
        try:
            # Get top story IDs
            url = f"{self.BASE_URL}/topstories.json"
            resp = self._get(url)
            story_ids = resp.json()[:min(limit, 50)]

            # Fetch each story detail
            for sid in story_ids:
                try:
                    item_url = f"{self.BASE_URL}/item/{sid}.json"
                    item_resp = self._get(item_url)
                    item = item_resp.json()
                    if item and item.get("type") == "story":
                        post = self._parse_item(item)
                        if post and self.validate_post(post):
                            posts.append(post)
                except Exception as e:
                    logger.warning(f"Failed to fetch HN story {sid}: {e}")
                    continue

        except Exception as e:
            logger.error(f"HN trending error: {e}")

        return posts[:limit]

    def _parse_algolia_hit(self, hit: dict) -> Optional[Post]:
        """Parse an Algolia search result."""
        try:
            created = hit.get("created_at_i", 0)
            timestamp = datetime.utcfromtimestamp(created) if created else datetime.utcnow()

            story_id = str(hit.get("objectID", ""))
            return Post(
                platform=self.PLATFORM,
                post_id=story_id,
                title=hit.get("title", "").strip() or "(no title)",
                content=(hit.get("story_text", "") or "").strip()[:2000],
                author=hit.get("author", "unknown"),
                url=hit.get("url", "") or f"https://news.ycombinator.com/item?id={story_id}",
                timestamp=timestamp,
                score=hit.get("points", 0) or 0,
                num_comments=hit.get("num_comments", 0) or 0,
                tags=list(hit.get("_tags", [])),
                metadata={
                    "hn_url": f"https://news.ycombinator.com/item?id={story_id}",
                },
            )
        except Exception as e:
            logger.warning(f"Failed to parse HN hit: {e}")
            return None

    def _parse_item(self, item: dict) -> Optional[Post]:
        """Parse a HN API item."""
        try:
            created = item.get("time", 0)
            timestamp = datetime.utcfromtimestamp(created) if created else datetime.utcnow()
            story_id = str(item.get("id", ""))

            return Post(
                platform=self.PLATFORM,
                post_id=story_id,
                title=(item.get("title", "") or "").strip(),
                content=(item.get("text", "") or "").strip()[:2000],
                author=item.get("by", "unknown"),
                url=item.get("url", "") or f"https://news.ycombinator.com/item?id={story_id}",
                timestamp=timestamp,
                score=item.get("score", 0) or 0,
                num_comments=len(item.get("kids", [])),
                tags=[],
                metadata={
                    "hn_url": f"https://news.ycombinator.com/item?id={story_id}",
                    "type": item.get("type", "story"),
                },
            )
        except Exception as e:
            logger.warning(f"Failed to parse HN item: {e}")
            return None
