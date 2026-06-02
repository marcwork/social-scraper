"""Platform scrapers package."""

from .base import BaseScraper
from .reddit import RedditScraper
from .hackernews import HackerNewsScraper
from .lobsters import LobstersScraper
from .devto import DevToScraper

SCRAPERS = {
    "reddit": RedditScraper,
    "hackernews": HackerNewsScraper,
    "lobsters": LobstersScraper,
    "devto": DevToScraper,
}

__all__ = [
    "BaseScraper",
    "RedditScraper",
    "HackerNewsScraper",
    "LobstersScraper",
    "DevToScraper",
    "SCRAPERS",
]
