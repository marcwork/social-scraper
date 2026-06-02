"""SQLite storage layer with deduplication support."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Post


class Database:
    """SQLite-backed storage for scraped posts with dedup."""

    SCHEMA = """
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        platform TEXT NOT NULL,
        post_id TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT DEFAULT '',
        author TEXT DEFAULT '',
        url TEXT DEFAULT '',
        timestamp TEXT,
        score INTEGER DEFAULT 0,
        num_comments INTEGER DEFAULT 0,
        tags TEXT DEFAULT '[]',
        metadata TEXT DEFAULT '{}',
        scraped_at TEXT NOT NULL,
        content_hash TEXT NOT NULL UNIQUE
    );

    CREATE INDEX IF NOT EXISTS idx_platform ON posts(platform);
    CREATE INDEX IF NOT EXISTS idx_timestamp ON posts(timestamp);
    CREATE INDEX IF NOT EXISTS idx_content_hash ON posts(content_hash);
    CREATE INDEX IF NOT EXISTS idx_author ON posts(author);
    """

    def __init__(self, db_path: str | Path = "social_scraper.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript(self.SCHEMA)
        self.conn.commit()

    def insert_post(self, post: Post) -> bool:
        """Insert a post. Returns True if inserted, False if duplicate."""
        try:
            d = post.to_dict()
            self.conn.execute(
                """INSERT INTO posts
                   (platform, post_id, title, content, author, url,
                    timestamp, score, num_comments, tags, metadata,
                    scraped_at, content_hash)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    d["platform"],
                    d["post_id"],
                    d["title"],
                    d["content"],
                    d["author"],
                    d["url"],
                    d["timestamp"],
                    d["score"],
                    d["num_comments"],
                    json.dumps(d["tags"]),
                    json.dumps(d["metadata"]),
                    d["scraped_at"],
                    d["content_hash"],
                ),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def insert_many(self, posts: list[Post]) -> tuple[int, int]:
        """Insert multiple posts. Returns (inserted, duplicates)."""
        inserted = 0
        duplicates = 0
        for post in posts:
            if self.insert_post(post):
                inserted += 1
            else:
                duplicates += 1
        return inserted, duplicates

    def search(
        self,
        keyword: Optional[str] = None,
        platform: Optional[str] = None,
        author: Optional[str] = None,
        limit: int = 100,
    ) -> list[Post]:
        """Search posts with optional filters."""
        conditions = []
        params = []

        if keyword:
            conditions.append("(title LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        if platform:
            conditions.append("platform = ?")
            params.append(platform)
        if author:
            conditions.append("author = ?")
            params.append(author)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"SELECT * FROM posts {where} ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        rows = self.conn.execute(query, params).fetchall()
        return [self._row_to_post(row) for row in rows]

    def get_stats(self) -> dict:
        """Get database statistics."""
        total = self.conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
        platforms = self.conn.execute(
            "SELECT platform, COUNT(*) as cnt FROM posts GROUP BY platform"
        ).fetchall()
        return {
            "total_posts": total,
            "by_platform": {row["platform"]: row["cnt"] for row in platforms},
        }

    def get_all_posts(self, limit: int = 10000) -> list[Post]:
        """Get all posts."""
        rows = self.conn.execute(
            "SELECT * FROM posts ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        return [self._row_to_post(row) for row in rows]

    def _row_to_post(self, row: sqlite3.Row) -> Post:
        return Post.from_dict(dict(row))

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
