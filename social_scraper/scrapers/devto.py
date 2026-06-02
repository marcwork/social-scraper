"""Dev.to scraper using the public Forem API."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from ..models import Post
from .base import BaseScraper

logger = logging.getLogger(__name__)


class DevToScraper(BaseScraper):
    """Scrape Dev.to via the public Forem API (no auth for reads)."""

    PLATFORM = "devto"
    BASE_URL = "https://dev.to/api"
    RATE_LIMIT_DELAY = 1.0

    def search(self, keyword: str, limit: int = 25) -> list[Post]:
        """Search Dev.to articles by keyword."""
        posts = []
        try:
            url = f"{self.BASE_URL}/articles"
            # Dev.to doesn't have a direct search param on /articles,
            # so we use /search/feed_content (undocumented but works)
            # or filter by tag if keyword looks like a tag
            # Fallback: use /articles with tag filter
            params = {
                "per_page": min(limit, 30),
                "tag": keyword.lower().replace(" ", ""),
            }

            resp = self._get(url, params)
            articles = resp.json()

            for article in articles:
                post = self._parse_article(article)
                if post and self.validate_post(post):
                    posts.append(post)

            # Also try the search endpoint
            if len(posts) < limit:
                try:
                    search_url = "https://dev.to/search/feed_content"
                    search_params = {
                        "per_page": min(limit, 30),
                        "search_fields": keyword,
                        "class_name": "Article",
                    }
                    resp2 = self._get(search_url, search_params)
                    data = resp2.json()
                    seen_ids = {p.post_id for p in posts}
                    for item in data.get("result", []):
                        if str(item.get("id", "")) not in seen_ids:
                            post = self._parse_search_result(item)
                            if post and self.validate_post(post):
                                posts.append(post)
                except Exception:
                    pass  # Search endpoint is undocumented, may fail

        except Exception as e:
            logger.error(f"Dev.to search error for '{keyword}': {e}")

        return posts[:limit]

    def fetch_trending(self, limit: int = 25) -> list[Post]:
        """Fetch top/trending articles from Dev.to."""
        posts = []
        try:
            url = f"{self.BASE_URL}/articles"
            params = {
                "per_page": min(limit, 30),
                "top": 7,  # Top articles from last 7 days
            }
            resp = self._get(url, params)
            articles = resp.json()

            for article in articles:
                post = self._parse_article(article)
                if post and self.validate_post(post):
                    posts.append(post)

        except Exception as e:
            logger.error(f"Dev.to trending error: {e}")

        return posts[:limit]

    def _parse_article(self, article: dict) -> Optional[Post]:
        """Parse a Dev.to API article object."""
        try:
            published = article.get("published_at", "")
            try:
                timestamp = datetime.fromisoformat(published.replace("Z", "+00:00")).replace(tzinfo=None)
            except (ValueError, AttributeError):
                timestamp = datetime.utcnow()

            tags = article.get("tag_list", [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            return Post(
                platform=self.PLATFORM,
                post_id=str(article.get("id", "")),
                title=(article.get("title", "") or "").strip(),
                content=(article.get("description", "") or "").strip()[:2000],
                author=article.get("user", {}).get("username", "unknown"),
                url=article.get("url", ""),
                timestamp=timestamp,
                score=article.get("public_reactions_count", 0) or article.get("positive_reactions_count", 0),
                num_comments=article.get("comments_count", 0),
                tags=tags,
                metadata={
                    "reading_time": article.get("reading_time_minutes", 0),
                    "cover_image": article.get("cover_image", ""),
                    "type_of": article.get("type_of", ""),
                },
            )
        except Exception as e:
            logger.warning(f"Failed to parse Dev.to article: {e}")
            return None

    def _parse_search_result(self, item: dict) -> Optional[Post]:
        """Parse a Dev.to search result."""
        try:
            return Post(
                platform=self.PLATFORM,
                post_id=str(item.get("id", "")),
                title=(item.get("title", "") or "").strip(),
                content="",
                author=item.get("user", {}).get("username", "unknown") if isinstance(item.get("user"), dict) else "unknown",
                url=f"https://dev.to{item.get('path', '')}",
                timestamp=datetime.utcnow(),
                score=item.get("public_reactions_count", 0),
                num_comments=item.get("comments_count", 0),
                tags=item.get("tag_list", []) if isinstance(item.get("tag_list"), list) else [],
                metadata={"source": "search"},
            )
        except Exception as e:
            logger.warning(f"Failed to parse Dev.to search result: {e}")
            return None
