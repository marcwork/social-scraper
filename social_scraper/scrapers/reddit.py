"""Reddit scraper using RSS feeds (public, no auth required) with JSON API fallback."""

from __future__ import annotations

import logging
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional
from xml.etree import ElementTree

from ..models import Post
from .base import BaseScraper

logger = logging.getLogger(__name__)


class RedditScraper(BaseScraper):
    """Scrape Reddit via RSS feeds (public, no auth required)."""

    PLATFORM = "reddit"
    BASE_URL = "https://www.reddit.com"
    RATE_LIMIT_DELAY = 2.0

    def search(self, keyword: str, limit: int = 25, subreddit: Optional[str] = None) -> list[Post]:
        """Search Reddit via RSS feeds."""
        posts = []
        try:
            if subreddit:
                url = f"{self.BASE_URL}/r/{subreddit}/search.rss"
                params = {"q": keyword, "limit": min(limit, 100), "restrict_sr": "on", "sort": "relevance"}
            else:
                url = f"{self.BASE_URL}/search.rss"
                params = {"q": keyword, "limit": min(limit, 100), "sort": "relevance"}

            resp = self._get(url, params)
            posts = self._parse_rss(resp.text)

        except Exception as e:
            logger.error(f"Reddit search error for '{keyword}': {e}")

        return posts[:limit]

    def fetch_trending(self, limit: int = 25, subreddit: str = "popular") -> list[Post]:
        """Fetch hot posts from Reddit via RSS."""
        posts = []
        try:
            url = f"{self.BASE_URL}/r/{subreddit}/hot.rss"
            params = {"limit": min(limit, 100)}
            resp = self._get(url, params)
            posts = self._parse_rss(resp.text)

        except Exception as e:
            logger.error(f"Reddit trending error: {e}")

        return posts[:limit]

    def _parse_rss(self, xml_text: str) -> list[Post]:
        """Parse Reddit RSS feed XML into Post objects."""
        posts = []
        try:
            # Reddit RSS uses Atom format with namespace
            ns = {
                "atom": "http://www.w3.org/2005/Atom",
                "media": "http://search.yahoo.com/mrss/",
            }
            root = ElementTree.fromstring(xml_text)

            for entry in root.findall(".//atom:entry", ns):
                post = self._parse_entry(entry, ns)
                if post and self.validate_post(post):
                    posts.append(post)

        except ElementTree.ParseError as e:
            logger.warning(f"Failed to parse RSS XML: {e}")

        return posts

    def _parse_entry(self, entry, ns: dict) -> Optional[Post]:
        """Parse a single RSS entry."""
        try:
            title_el = entry.find("atom:title", ns)
            title = title_el.text.strip() if title_el is not None and title_el.text else ""

            link_el = entry.find("atom:link", ns)
            url = link_el.get("href", "") if link_el is not None else ""

            # Extract post ID from URL
            post_id = ""
            id_match = re.search(r"/comments/(\w+)/", url)
            if id_match:
                post_id = id_match.group(1)
            else:
                id_el = entry.find("atom:id", ns)
                post_id = id_el.text.strip() if id_el is not None and id_el.text else url

            author_el = entry.find("atom:author/atom:name", ns)
            author = author_el.text.strip() if author_el is not None and author_el.text else "[unknown]"
            # Reddit RSS author format: /u/username
            author = author.replace("/u/", "")

            updated_el = entry.find("atom:updated", ns)
            timestamp = datetime.utcnow()
            if updated_el is not None and updated_el.text:
                try:
                    timestamp = datetime.fromisoformat(updated_el.text.replace("Z", "+00:00")).replace(tzinfo=None)
                except ValueError:
                    pass

            content_el = entry.find("atom:content", ns)
            content = ""
            if content_el is not None and content_el.text:
                # Strip HTML tags from content
                content = re.sub(r"<[^>]+>", " ", content_el.text)
                content = re.sub(r"\s+", " ", content).strip()[:2000]

            # Try to extract subreddit from the category or URL
            subreddit = ""
            cat_el = entry.find("atom:category", ns)
            if cat_el is not None:
                subreddit = cat_el.get("label", "") or cat_el.get("term", "")
            if not subreddit:
                sub_match = re.search(r"/r/(\w+)/", url)
                if sub_match:
                    subreddit = sub_match.group(1)

            return Post(
                platform=self.PLATFORM,
                post_id=post_id,
                title=title,
                content=content,
                author=author,
                url=url,
                timestamp=timestamp,
                score=0,  # RSS doesn't include score
                num_comments=0,
                tags=[subreddit] if subreddit else [],
                metadata={
                    "subreddit": subreddit,
                    "source": "rss",
                },
            )
        except Exception as e:
            logger.warning(f"Failed to parse Reddit RSS entry: {e}")
            return None
