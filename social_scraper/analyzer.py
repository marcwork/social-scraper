"""Analysis module: word frequency, trends, and sentiment analysis."""

from __future__ import annotations

import re
import math
from collections import Counter
from datetime import datetime
from typing import Optional

from .models import Post


# ── Sentiment analysis (rule-based, no external deps) ──────────────────

# AFINN-style word list (subset of common sentiment words)
_POSITIVE_WORDS = set(
    "good great awesome amazing excellent wonderful fantastic best love loved "
    "beautiful brilliant cool exciting fun happy helpful impressive incredible "
    "interesting nice perfect powerful remarkable stunning superb terrific "
    "useful valuable easy fast free open simple elegant clean innovative "
    "efficient outstanding extraordinary delightful pleasant positive growth "
    "success win winning breakthrough revolutionary game-changing".split()
)

_NEGATIVE_WORDS = set(
    "bad terrible awful horrible worst hate hated ugly boring broken crash "
    "critical dangerous dead disappointing disaster error evil fail failed "
    "failure frustrating bug bugs issue issues problem problems slow stupid "
    "terrible toxic ugly useless vulnerability weak wrong annoying confusing "
    "difficult expensive painful negative loss losing decline scam fraud "
    "malware attack breach vulnerability exploit".split()
)


def _tokenize(text: str) -> list[str]:
    """Simple word tokenizer."""
    text = text.lower()
    text = re.sub(r"https?://\S+", "", text)  # remove URLs
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    return [w for w in text.split() if len(w) > 1]


class SentimentAnalyzer:
    """Simple rule-based sentiment analyzer."""

    @staticmethod
    def analyze(text: str) -> dict:
        """Analyze sentiment of text. Returns score (-1 to 1) and label."""
        tokens = _tokenize(text)
        if not tokens:
            return {"score": 0.0, "label": "neutral", "positive": 0, "negative": 0}

        pos = sum(1 for t in tokens if t in _POSITIVE_WORDS)
        neg = sum(1 for t in tokens if t in _NEGATIVE_WORDS)
        total = pos + neg

        if total == 0:
            score = 0.0
        else:
            score = (pos - neg) / total

        if score > 0.15:
            label = "positive"
        elif score < -0.15:
            label = "negative"
        else:
            label = "neutral"

        return {"score": round(score, 3), "label": label, "positive": pos, "negative": neg}


class Analyzer:
    """Analyze collections of posts."""

    # Common stop words to exclude from word frequency
    STOP_WORDS = set(
        "the a an and or but in on at to for of is it this that was were "
        "be been being have has had do does did will would could should may "
        "can with from by as are not no its my your his her our their we he "
        "she they you me us him them what which who whom how when where why "
        "all any both each few more most other some such than too very just "
        "about after before between into through during over again further "
        "then once here there so if because until while re ve ll ve don didn "
        "de la el en les des der die das und".split()
    )

    def __init__(self, posts: list[Post]):
        self.posts = posts
        self.sentiment = SentimentAnalyzer()

    def word_frequency(self, top_n: int = 30, min_length: int = 3) -> list[tuple[str, int]]:
        """Get top word frequencies across all post titles and content."""
        counter = Counter()
        for post in self.posts:
            text = f"{post.title} {post.content}"
            tokens = _tokenize(text)
            tokens = [
                t for t in tokens
                if len(t) >= min_length and t not in self.STOP_WORDS
            ]
            counter.update(tokens)
        return counter.most_common(top_n)

    def platform_distribution(self) -> dict[str, int]:
        """Distribution of posts per platform."""
        counter = Counter(post.platform for post in self.posts)
        return dict(counter.most_common())

    def engagement_stats(self) -> dict:
        """Compute engagement statistics."""
        if not self.posts:
            return {"total": 0}

        scores = [p.score for p in self.posts]
        comments = [p.num_comments for p in self.posts]

        return {
            "total_posts": len(self.posts),
            "avg_score": round(sum(scores) / len(scores), 1),
            "max_score": max(scores),
            "min_score": min(scores),
            "median_score": sorted(scores)[len(scores) // 2],
            "avg_comments": round(sum(comments) / len(comments), 1),
            "max_comments": max(comments),
            "total_engagement": sum(scores) + sum(comments),
        }

    def top_posts(self, n: int = 10, sort_by: str = "score") -> list[Post]:
        """Get top N posts by score or comments."""
        key = lambda p: getattr(p, sort_by, 0)
        return sorted(self.posts, key=key, reverse=True)[:n]

    def sentiment_analysis(self) -> dict:
        """Perform sentiment analysis on all posts."""
        results = []
        for post in self.posts:
            text = f"{post.title} {post.content}"
            s = self.sentiment.analyze(text)
            s["post_id"] = post.post_id
            s["platform"] = post.platform
            s["title"] = post.title[:80]
            results.append(s)

        if not results:
            return {"overall": "neutral", "distribution": {}, "avg_score": 0, "posts": []}

        labels = Counter(r["label"] for r in results)
        avg_score = sum(r["score"] for r in results) / len(results)

        return {
            "overall": max(labels, key=labels.get) if labels else "neutral",
            "distribution": dict(labels),
            "avg_score": round(avg_score, 3),
            "posts": sorted(results, key=lambda x: x["score"]),
        }

    def timeline_trend(self, bucket: str = "day") -> list[dict]:
        """Group posts by time bucket and show activity trend."""
        buckets: dict[str, list[Post]] = {}

        for post in self.posts:
            if not post.timestamp:
                continue
            if bucket == "hour":
                key = post.timestamp.strftime("%Y-%m-%d %H:00")
            elif bucket == "day":
                key = post.timestamp.strftime("%Y-%m-%d")
            elif bucket == "week":
                key = post.timestamp.strftime("%Y-W%W")
            else:
                key = post.timestamp.strftime("%Y-%m")

            buckets.setdefault(key, []).append(post)

        trend = []
        for period in sorted(buckets.keys()):
            posts_in_bucket = buckets[period]
            trend.append({
                "period": period,
                "count": len(posts_in_bucket),
                "avg_score": round(
                    sum(p.score for p in posts_in_bucket) / len(posts_in_bucket), 1
                ),
            })

        return trend

    def generate_text_wordcloud(self, width: int = 60, top_n: int = 20) -> str:
        """Generate an ASCII text-based word cloud visualization."""
        freq = self.word_frequency(top_n=top_n)
        if not freq:
            return "(No words to display)"

        max_count = freq[0][1]
        lines = []
        lines.append("=" * width)
        lines.append("  WORD CLOUD (text representation)")
        lines.append("=" * width)

        for word, count in freq:
            bar_len = int((count / max_count) * (width - 25))
            bar = "█" * max(bar_len, 1)
            lines.append(f"  {word:<18} {bar} ({count})")

        lines.append("=" * width)
        return "\n".join(lines)

    def full_report(self) -> str:
        """Generate a comprehensive text report."""
        lines = []
        lines.append("╔" + "═" * 60 + "╗")
        lines.append("║  SOCIAL MEDIA SCRAPER — ANALYSIS REPORT" + " " * 19 + "║")
        lines.append("╚" + "═" * 60 + "╝")
        lines.append("")

        # Platform distribution
        dist = self.platform_distribution()
        lines.append("📊 PLATFORM DISTRIBUTION")
        lines.append("-" * 40)
        for platform, count in dist.items():
            pct = (count / len(self.posts) * 100) if self.posts else 0
            bar = "▓" * int(pct / 2)
            lines.append(f"  {platform:<15} {count:>4}  {bar} ({pct:.1f}%)")
        lines.append("")

        # Engagement stats
        stats = self.engagement_stats()
        lines.append("📈 ENGAGEMENT STATISTICS")
        lines.append("-" * 40)
        for key, val in stats.items():
            lines.append(f"  {key:<20} {val}")
        lines.append("")

        # Sentiment
        sentiment = self.sentiment_analysis()
        lines.append("🎭 SENTIMENT ANALYSIS")
        lines.append("-" * 40)
        lines.append(f"  Overall:    {sentiment['overall']}")
        lines.append(f"  Avg Score:  {sentiment['avg_score']}")
        for label, count in sentiment.get("distribution", {}).items():
            lines.append(f"  {label:<12} {count}")
        lines.append("")

        # Word cloud
        lines.append("☁️  WORD FREQUENCY")
        lines.append(self.generate_text_wordcloud())
        lines.append("")

        # Top posts
        top = self.top_posts(5)
        lines.append("🏆 TOP 5 POSTS BY SCORE")
        lines.append("-" * 40)
        for i, post in enumerate(top, 1):
            lines.append(f"  {i}. [{post.platform}] {post.title[:50]}")
            lines.append(f"     Score: {post.score} | Comments: {post.num_comments}")
            lines.append(f"     {post.url}")
            lines.append("")

        # Timeline
        trend = self.timeline_trend()
        if trend:
            lines.append("📅 ACTIVITY TIMELINE")
            lines.append("-" * 40)
            max_c = max(t["count"] for t in trend) if trend else 1
            for t in trend[-10:]:  # Last 10 periods
                bar_len = int((t["count"] / max_c) * 30)
                bar = "▒" * max(bar_len, 1)
                lines.append(f"  {t['period']}  {bar} {t['count']} posts (avg: {t['avg_score']})")
            lines.append("")

        return "\n".join(lines)
