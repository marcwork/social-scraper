"""Data models for scraped social media posts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class Post:
    """Unified social media post model across all platforms."""

    platform: str  # reddit, hackernews, lobsters, etc.
    post_id: str
    title: str
    content: str
    author: str
    url: str
    timestamp: datetime
    score: int = 0
    num_comments: int = 0
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    scraped_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def content_hash(self) -> str:
        """Generate a unique hash for deduplication."""
        raw = f"{self.platform}:{self.post_id}:{self.title}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat() if self.timestamp else None
        d["scraped_at"] = self.scraped_at.isoformat() if self.scraped_at else None
        d["content_hash"] = self.content_hash
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Post":
        """Reconstruct a Post from a dictionary."""
        data = dict(data)
        data.pop("content_hash", None)
        for key in ("timestamp", "scraped_at"):
            val = data.get(key)
            if isinstance(val, str):
                try:
                    data[key] = datetime.fromisoformat(val)
                except ValueError:
                    data[key] = datetime.utcnow()
        if isinstance(data.get("tags"), str):
            try:
                data["tags"] = json.loads(data["tags"])
            except (json.JSONDecodeError, TypeError):
                data["tags"] = []
        if isinstance(data.get("metadata"), str):
            try:
                data["metadata"] = json.loads(data["metadata"])
            except (json.JSONDecodeError, TypeError):
                data["metadata"] = {}
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
