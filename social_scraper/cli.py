"""Command-line interface for Social Media Data Scraper."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from . import __version__
from .scrapers import SCRAPERS
from .database import Database
from .exporter import Exporter
from .analyzer import Analyzer


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cmd_scrape(args):
    """Scrape social media platforms."""
    setup_logging(args.verbose)
    logger = logging.getLogger("cli.scrape")

    platforms = args.platforms.split(",") if args.platforms != "all" else list(SCRAPERS.keys())
    db = Database(args.db)

    total_new = 0
    total_dup = 0

    for platform_name in platforms:
        platform_name = platform_name.strip().lower()
        if platform_name not in SCRAPERS:
            logger.warning(f"Unknown platform: {platform_name}. Skipping.")
            continue

        scraper_cls = SCRAPERS[platform_name]
        scraper = scraper_cls(timeout=args.timeout)

        logger.info(f"Scraping {platform_name}...")

        if args.keyword:
            posts = scraper.search(args.keyword, limit=args.limit)
            logger.info(f"  Search '{args.keyword}': found {len(posts)} posts")
        else:
            posts = scraper.fetch_trending(limit=args.limit)
            logger.info(f"  Trending: found {len(posts)} posts")

        inserted, dupes = db.insert_many(posts)
        total_new += inserted
        total_dup += dupes
        logger.info(f"  Stored: {inserted} new, {dupes} duplicates skipped")

    stats = db.get_stats()
    db.close()

    print(f"\n✅ Scraping complete!")
    print(f"   New posts:     {total_new}")
    print(f"   Duplicates:    {total_dup}")
    print(f"   Total in DB:   {stats['total_posts']}")
    print(f"   By platform:   {json.dumps(stats['by_platform'])}")


def cmd_export(args):
    """Export data from database."""
    setup_logging(args.verbose)
    db = Database(args.db)

    posts = db.search(
        keyword=args.keyword,
        platform=args.platform,
        limit=args.limit,
    )
    db.close()

    if not posts:
        print("No posts found matching criteria.")
        return

    outpath = Path(args.output)
    fmt = args.format or outpath.suffix.lstrip(".")

    if fmt == "csv":
        Exporter.to_csv(posts, outpath)
    elif fmt == "json":
        Exporter.to_json(posts, outpath)
    elif fmt == "jsonl":
        Exporter.to_jsonl(posts, outpath)
    else:
        print(f"Unknown format: {fmt}. Use csv, json, or jsonl.")
        return

    print(f"✅ Exported {len(posts)} posts to {outpath}")


def cmd_analyze(args):
    """Analyze scraped data."""
    setup_logging(args.verbose)
    db = Database(args.db)

    posts = db.search(
        keyword=args.keyword,
        platform=args.platform,
        limit=args.limit,
    )
    db.close()

    if not posts:
        print("No posts to analyze. Run 'scrape' first.")
        return

    analyzer = Analyzer(posts)

    if args.report:
        report = analyzer.full_report()
        print(report)
        if args.output:
            Path(args.output).write_text(report, encoding="utf-8")
            print(f"\n📄 Report saved to {args.output}")
        return

    if args.wordcloud:
        print(analyzer.generate_text_wordcloud())
        return

    if args.sentiment:
        result = analyzer.sentiment_analysis()
        print(f"\n🎭 Sentiment Analysis")
        print(f"   Overall:      {result['overall']}")
        print(f"   Avg Score:    {result['avg_score']}")
        print(f"   Distribution: {result['distribution']}")
        print(f"\n   Most negative posts:")
        for p in result["posts"][:3]:
            print(f"     [{p['score']:.2f}] {p['title']}")
        print(f"\n   Most positive posts:")
        for p in result["posts"][-3:]:
            print(f"     [{p['score']:.2f}] {p['title']}")
        return

    if args.top:
        top = analyzer.top_posts(n=args.top, sort_by=args.sort_by)
        print(f"\n🏆 Top {len(top)} posts by {args.sort_by}:")
        for i, post in enumerate(top, 1):
            print(f"  {i}. [{post.platform}] {post.title[:60]}")
            print(f"     Score: {post.score} | Comments: {post.num_comments}")
        return

    # Default: full report
    print(analyzer.full_report())


def cmd_stats(args):
    """Show database statistics."""
    setup_logging(args.verbose)
    db = Database(args.db)
    stats = db.get_stats()
    db.close()

    print(f"\n📊 Database Statistics ({args.db})")
    print(f"   Total posts: {stats['total_posts']}")
    if stats["by_platform"]:
        print(f"   By platform:")
        for platform, count in stats["by_platform"].items():
            print(f"     {platform}: {count}")
    else:
        print("   (empty database)")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="social-scraper",
        description="🔍 Social Media Data Scraper — Collect, analyze, and export social media data",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--db", default="social_scraper.db", help="SQLite database path")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")

    subs = parser.add_subparsers(dest="command", help="Available commands")

    # ── scrape ──
    p_scrape = subs.add_parser("scrape", help="Scrape social media platforms")
    p_scrape.add_argument(
        "-p", "--platforms", default="all",
        help="Comma-separated platforms (reddit,hackernews,lobsters) or 'all'"
    )
    p_scrape.add_argument("-k", "--keyword", help="Search keyword/hashtag")
    p_scrape.add_argument("-l", "--limit", type=int, default=25, help="Max posts per platform")
    p_scrape.add_argument("--timeout", type=int, default=30, help="Request timeout (seconds)")
    p_scrape.set_defaults(func=cmd_scrape)

    # ── export ──
    p_export = subs.add_parser("export", help="Export data to CSV/JSON/JSONL")
    p_export.add_argument("-o", "--output", required=True, help="Output file path")
    p_export.add_argument("-f", "--format", choices=["csv", "json", "jsonl"], help="Output format")
    p_export.add_argument("-k", "--keyword", help="Filter by keyword")
    p_export.add_argument("--platform", help="Filter by platform")
    p_export.add_argument("-l", "--limit", type=int, default=1000, help="Max posts to export")
    p_export.set_defaults(func=cmd_export)

    # ── analyze ──
    p_analyze = subs.add_parser("analyze", help="Analyze scraped data")
    p_analyze.add_argument("-k", "--keyword", help="Filter by keyword")
    p_analyze.add_argument("--platform", help="Filter by platform")
    p_analyze.add_argument("-l", "--limit", type=int, default=5000, help="Max posts to analyze")
    p_analyze.add_argument("--report", action="store_true", help="Generate full analysis report")
    p_analyze.add_argument("--wordcloud", action="store_true", help="Show word frequency cloud")
    p_analyze.add_argument("--sentiment", action="store_true", help="Show sentiment analysis")
    p_analyze.add_argument("--top", type=int, help="Show top N posts")
    p_analyze.add_argument("--sort-by", default="score", choices=["score", "num_comments"])
    p_analyze.add_argument("-o", "--output", help="Save report to file")
    p_analyze.set_defaults(func=cmd_analyze)

    # ── stats ──
    p_stats = subs.add_parser("stats", help="Show database statistics")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
