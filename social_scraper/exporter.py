"""Export scraped data to CSV, JSON, and JSONL formats."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Post


class Exporter:
    """Export posts to various file formats."""

    @staticmethod
    def to_csv(posts: list[Post], filepath: str | Path) -> Path:
        """Export posts to CSV file."""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        if not posts:
            filepath.write_text("")
            return filepath

        fieldnames = [
            "platform", "post_id", "title", "content", "author",
            "url", "timestamp", "score", "num_comments", "tags",
            "content_hash", "scraped_at",
        ]

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for post in posts:
                row = post.to_dict()
                row["tags"] = ", ".join(row.get("tags", []))
                writer.writerow(row)

        return filepath

    @staticmethod
    def to_json(posts: list[Post], filepath: str | Path, indent: int = 2) -> Path:
        """Export posts to JSON file."""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        data = [post.to_dict() for post in posts]
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False, default=str)

        return filepath

    @staticmethod
    def to_jsonl(posts: list[Post], filepath: str | Path) -> Path:
        """Export posts to JSON Lines file."""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            for post in posts:
                line = json.dumps(post.to_dict(), ensure_ascii=False, default=str)
                f.write(line + "\n")

        return filepath
