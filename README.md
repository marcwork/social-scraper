# 🔍 Social Media Data Scraper

A multi-platform social media data collection, analysis, and export tool. Scrapes public data from **Reddit**, **Hacker News**, **Lobste.rs**, and **Dev.to** — with keyword-based search, automatic deduplication, sentiment analysis, and multiple export formats.

Built as a production-quality CLI tool for data collection and social media research.

## ✨ Features

- **Multi-Platform Scraping** — Reddit (RSS), Hacker News (API + Algolia), Lobste.rs (JSON), Dev.to (Forem API)
- **Keyword Search** — Search across all platforms by keyword/hashtag
- **Trending/Hot Posts** — Fetch currently trending content
- **Automatic Deduplication** — SHA-256 hash-based duplicate detection via SQLite
- **Data Validation** — All scraped data validated before storage
- **Multiple Export Formats** — CSV, JSON, JSONL
- **Built-in Analytics**
  - Word frequency analysis (text-based word cloud)
  - Sentiment analysis (rule-based, no API keys needed)
  - Engagement statistics
  - Platform distribution
  - Timeline/trend analysis
  - Top posts ranking
- **Rate Limiting** — Respects platform rate limits
- **SQLite Storage** — Persistent local database, no server required

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/social-scraper.git
cd social-scraper

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

### Requirements

- Python 3.8+
- `requests` — HTTP client
- `pandas` — Data manipulation
- `beautifulsoup4` — HTML parsing

## 🚀 Usage

### Scrape Data

```bash
# Search all platforms for a keyword
python -m social_scraper scrape -k "python" -l 25

# Scrape specific platforms
python -m social_scraper scrape -k "machine learning" -p hackernews,devto -l 50

# Fetch trending posts (no keyword = trending mode)
python -m social_scraper scrape -l 30

# Use a custom database path
python -m social_scraper --db my_data.db scrape -k "rust" -l 20

# Verbose logging
python -m social_scraper -v scrape -k "AI" -l 15
```

### Export Data

```bash
# Export to CSV
python -m social_scraper export -o output/data.csv -f csv

# Export to JSON
python -m social_scraper export -o output/data.json -f json

# Export to JSON Lines
python -m social_scraper export -o output/data.jsonl -f jsonl

# Filter exports by keyword or platform
python -m social_scraper export -o output/hn_python.csv -f csv --platform hackernews -k "python"
```

### Analyze Data

```bash
# Full analysis report
python -m social_scraper analyze --report

# Save report to file
python -m social_scraper analyze --report -o report.txt

# Word frequency cloud
python -m social_scraper analyze --wordcloud

# Sentiment analysis
python -m social_scraper analyze --sentiment

# Top posts by score
python -m social_scraper analyze --top 10

# Top posts by comments
python -m social_scraper analyze --top 10 --sort-by num_comments

# Filter analysis by platform
python -m social_scraper analyze --report --platform hackernews
```

### Database Stats

```bash
python -m social_scraper stats
```

## 🏗️ Architecture

```
social_scraper/
├── __init__.py          # Package metadata
├── __main__.py          # Entry point for `python -m`
├── cli.py               # argparse CLI interface
├── models.py            # Unified Post dataclass
├── database.py          # SQLite storage + dedup
├── exporter.py          # CSV/JSON/JSONL export
├── analyzer.py          # Analytics & sentiment
└── scrapers/
    ├── __init__.py      # Scraper registry
    ├── base.py          # Abstract base scraper
    ├── reddit.py        # Reddit RSS scraper
    ├── hackernews.py    # HN API + Algolia scraper
    ├── lobsters.py      # Lobste.rs JSON scraper
    └── devto.py         # Dev.to Forem API scraper
```

### Data Flow

```
[Platform APIs/RSS] → [Scrapers] → [Validation] → [Dedup] → [SQLite DB]
                                                                  ↓
                                              [Export: CSV/JSON] ← [Analyzer]
```

### Unified Data Model

Every post from any platform is normalized into:

| Field          | Type       | Description                         |
|----------------|------------|-------------------------------------|
| `platform`     | string     | Source platform (reddit, hackernews) |
| `post_id`      | string     | Platform-specific post ID           |
| `title`        | string     | Post title                          |
| `content`      | string     | Post body/description               |
| `author`       | string     | Author username                     |
| `url`          | string     | Original post URL                   |
| `timestamp`    | datetime   | Publication time                    |
| `score`        | int        | Upvotes/points                      |
| `num_comments` | int        | Comment count                       |
| `tags`         | list[str]  | Tags/subreddits/categories          |
| `content_hash` | string     | SHA-256 hash for dedup              |
| `metadata`     | dict       | Platform-specific extra data        |

## 🔧 Extending

### Add a New Platform Scraper

1. Create `social_scraper/scrapers/myplatform.py`:

```python
from .base import BaseScraper
from ..models import Post

class MyPlatformScraper(BaseScraper):
    PLATFORM = "myplatform"
    BASE_URL = "https://api.myplatform.com"
    RATE_LIMIT_DELAY = 1.0

    def search(self, keyword: str, limit: int = 25) -> list[Post]:
        # Implement search logic
        ...

    def fetch_trending(self, limit: int = 25) -> list[Post]:
        # Implement trending logic
        ...
```

2. Register in `social_scraper/scrapers/__init__.py`:

```python
from .myplatform import MyPlatformScraper
SCRAPERS["myplatform"] = MyPlatformScraper
```

## 📊 Sample Output

### Analysis Report

```
╔════════════════════════════════════════════════════════════╗
║  SOCIAL MEDIA SCRAPER — ANALYSIS REPORT                   ║
╚════════════════════════════════════════════════════════════╝

📊 PLATFORM DISTRIBUTION
  reddit            45  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ (33.1%)
  hackernews        45  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ (33.1%)
  devto             31  ▓▓▓▓▓▓▓▓▓▓▓ (22.8%)
  lobsters          15  ▓▓▓▓▓ (11.0%)

🎭 SENTIMENT ANALYSIS
  Overall:    neutral
  Avg Score:  0.081
  neutral      104  |  positive  21  |  negative  11
```

## ⚠️ Ethical Usage

This tool accesses **publicly available** data through official APIs and RSS feeds. Please:

- Respect platform Terms of Service
- Use reasonable rate limits (built-in)
- Don't use for spam, harassment, or surveillance
- Attribute data sources appropriately
- Comply with local data protection regulations (GDPR, etc.)

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
