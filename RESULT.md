# Social Media Data Scraper — 실행 결과

## 프로젝트 개요

Multi-platform social media data scraper & analyzer. 4개 플랫폼(Reddit, Hacker News, Lobste.rs, Dev.to)에서 공개 API/RSS를 통해 데이터를 수집, 분석, 내보내기하는 CLI 도구.

## 테스트 실행 결과 (2026-06-02)

### 1. 데이터 수집 (Scrape)

#### 키워드 "python" 검색 (15개/플랫폼)
```
Platform     | Found | New | Duplicates
-------------|-------|-----|----------
reddit       |    15 |  15 | 0
hackernews   |    15 |  15 | 0
lobsters     |     0 |   0 | 0 (키워드 매치 없음)
devto        |    15 |  15 | 0
Total        |    45 |  45 | 0
```

#### 키워드 "AI machine learning" 검색
```
Platform     | Found | New | Duplicates
-------------|-------|-----|----------
reddit       |    15 |  15 | 0
hackernews   |    15 |  15 | 0
lobsters     |     0 |   0 | 0
devto        |     1 |   1 | 0
Total        |    31 |  31 | 0
```

#### 트렌딩 수집 (키워드 없이)
```
Platform     | Found | New | Duplicates
-------------|-------|-----|----------
reddit       |    15 |  15 | 0
hackernews   |    15 |  15 | 0
lobsters     |    15 |  15 | 0
devto        |    15 |  15 | 0
Total        |    60 |  60 | 0
```

#### 중복 제거 테스트
```
"python" 재검색 (hackernews, 10개) → 0 new, 10 duplicates ✅
```

### 2. 최종 데이터베이스 통계
```
Total posts: 136
  reddit:     45 (33.1%)
  hackernews: 45 (33.1%)
  devto:      31 (22.8%)
  lobsters:   15 (11.0%)
```

### 3. 데이터 내보내기 (Export)

| Format | File                  | Size   | Records |
|--------|-----------------------|--------|---------|
| CSV    | output/posts.csv      | 59 KB  | 136     |
| JSON   | output/posts.json     | 108 KB | 136     |
| JSONL  | output/posts.jsonl    | 96 KB  | 136     |

### 4. 분석 결과 (Analyze)

#### 플랫폼 분포
```
reddit       45  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ (33.1%)
hackernews   45  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ (33.1%)
devto        31  ▓▓▓▓▓▓▓▓▓▓▓      (22.8%)
lobsters     15  ▓▓▓▓▓             (11.0%)
```

#### Engagement 통계
```
Total posts:       136
Average score:     178.2
Max score:         2,214 (HN: "Uv is the best thing to happen to Python")
Average comments:  69.0
Max comments:      1,324
Total engagement:  33,616
```

#### 감성 분석
```
Overall:     neutral
Avg Score:   0.081
Distribution: neutral=104, positive=21, negative=11
```

#### 상위 게시물 (Score 기준)
1. **[HN] Uv is the best thing to happen to the Python ecosystem** — 2,214 pts, 1,324 comments
2. **[HN] Sunsetting Python 2** — 1,616 pts, 704 comments
3. **[HN] The newest Instagram "exploit" is the goofiest I've seen** — 1,545 pts, 95 comments
4. **[HN] Grumpy: Go running Python** — 1,411 pts, 451 comments
5. **[HN] A from-scratch tour of Bitcoin in Python** — 1,208 pts, 277 comments

#### 상위 Word Frequency
```
learning (61), python (58), machine (41), comments (39), agent (14),
data (10), built (10), job (10), time (9)
```

### 5. CLI 명령어 검증

| Command                          | Status |
|----------------------------------|--------|
| `scrape -k "keyword"`           | ✅     |
| `scrape -p platform1,platform2` | ✅     |
| `scrape` (trending)             | ✅     |
| `export -f csv`                 | ✅     |
| `export -f json`                | ✅     |
| `export -f jsonl`               | ✅     |
| `analyze --report`              | ✅     |
| `analyze --wordcloud`           | ✅     |
| `analyze --sentiment`           | ✅     |
| `analyze --top N`               | ✅     |
| `stats`                         | ✅     |
| Deduplication                   | ✅     |
| `--help`                        | ✅     |
| `--version`                     | ✅     |

## 기술 스택

- **Python 3.12** — Core language
- **requests** — HTTP client with rate limiting
- **SQLite** — Persistent storage with hash-based dedup
- **argparse** — CLI interface
- **pandas** — Data manipulation (available for extended analysis)
- **beautifulsoup4** — HTML parsing support

## 프로젝트 구조

```
social-scraper/
├── README.md                 # 설치/사용법 문서
├── RESULT.md                 # 이 파일 (실행 결과)
├── LICENSE                   # MIT License
├── requirements.txt          # 의존성
├── setup.py                  # 패키지 설정
├── .gitignore
├── social_scraper/
│   ├── __init__.py           # 패키지 메타데이터
│   ├── __main__.py           # python -m 엔트리포인트
│   ├── cli.py                # CLI 인터페이스 (scrape/export/analyze/stats)
│   ├── models.py             # 통합 Post 데이터 모델
│   ├── database.py           # SQLite 저장소 + 중복 제거
│   ├── exporter.py           # CSV/JSON/JSONL 내보내기
│   ├── analyzer.py           # 분석 (워드클라우드, 감성, 트렌드)
│   └── scrapers/
│       ├── __init__.py       # 스크래퍼 레지스트리
│       ├── base.py           # 추상 베이스 스크래퍼
│       ├── reddit.py         # Reddit RSS 스크래퍼
│       ├── hackernews.py     # HN API + Algolia 스크래퍼
│       ├── lobsters.py       # Lobste.rs JSON 스크래퍼
│       └── devto.py          # Dev.to Forem API 스크래퍼
└── output/                   # 실행 결과물
    ├── test.db               # SQLite 데이터베이스 (136 posts)
    ├── posts.csv             # CSV 내보내기
    ├── posts.json            # JSON 내보내기
    ├── posts.jsonl           # JSONL 내보내기
    └── analysis_report.txt   # 분석 리포트
```

## 주요 설계 결정

1. **RSS 기반 Reddit 스크래핑** — Reddit JSON API가 서버 IP에서 차단되어 RSS 피드 사용 (안정적이고 인증 불필요)
2. **Algolia + Firebase 이중 API** — HN 검색은 Algolia, 트렌딩은 Firebase API 사용
3. **Rule-based 감성 분석** — 외부 API 키 없이 동작하도록 AFINN 스타일 사전 기반
4. **SHA-256 해시 중복 제거** — platform:post_id:title 조합으로 고유 해시 생성
5. **확장 가능한 스크래퍼 구조** — BaseScraper 상속으로 새 플랫폼 추가 용이
