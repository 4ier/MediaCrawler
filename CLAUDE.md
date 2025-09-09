# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MediaCrawler is a powerful multi-platform social media data collection tool that supports crawling public information from mainstream platforms including Xiaohongshu (XHS), Douyin (TikTok), Kuaishou, Bilibili, Weibo, Tieba, and Zhihu. The project uses Playwright browser automation framework to maintain login sessions and avoid complex JS reverse engineering.

## Development Commands

### Environment Setup
```bash
# Install dependencies using uv (recommended)
uv sync

# Install Playwright browsers
uv run playwright install

# Alternative: Using Python venv (not recommended)
python -m venv venv
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
playwright install
```

### Running the Crawler
```bash
# Basic search crawling with QR code login
uv run main.py --platform xhs --lt qrcode --type search

# Crawl specific posts by ID
uv run main.py --platform xhs --lt qrcode --type detail

# Crawl creator homepage data
uv run main.py --platform xhs --lt qrcode --type creator

# Save to SQLite (recommended for individual use)
uv run main.py --platform xhs --lt qrcode --type search --save_data_option sqlite

# Save to MySQL
uv run main.py --platform xhs --lt qrcode --type search --save_data_option db

# Save to Feishu (Lark) Multi-dimensional Table
uv run main.py --platform xhs --lt qrcode --type search --save_data_option feishu

# See all available options
uv run main.py --help
```

### Database Management
```bash
# Initialize MySQL database tables (run once before first MySQL use)
uv run db.py
```

### Testing
```bash
# Run specific test files
python test/test_utils.py
python test/test_proxy_ip_pool.py
python test/test_redis_cache.py
python test/test_expiring_local_cache.py
```

### Type Checking
```bash
# Run MyPy type checking (configuration in mypy.ini)
mypy .
```

### Documentation (VitePress)
```bash
# Start documentation development server
npm run docs:dev

# Build documentation
npm run docs:build

# Preview built documentation
npm run docs:preview
```

## Architecture

### Core Components

- **main.py**: Entry point with CrawlerFactory pattern for platform selection
- **base/base_crawler.py**: Abstract base class defining crawler interface
- **media_platform/**: Platform-specific crawler implementations (xhs, douyin, kuaishou, bilibili, weibo, tieba, zhihu)
- **config/**: Configuration files per platform and database settings
- **db.py**: Database management and initialization
- **async_db.py / async_sqlite_db.py**: Async database connection handling

### Platform Support

Supported platforms (use with --platform flag):
- `xhs`: Xiaohongshu (Little Red Book)
- `dy`: Douyin (TikTok China)
- `ks`: Kuaishou
- `bili`: Bilibili
- `wb`: Weibo
- `tieba`: Baidu Tieba
- `zhihu`: Zhihu

### Data Storage Options

Configure via `--save_data_option`:
- `sqlite`: SQLite database (recommended for personal use)
- `db`: MySQL database (requires setup)
- `csv`: CSV files in data/ directory
- `json`: JSON files in data/ directory
- `feishu`: Feishu (Lark) Multi-dimensional Tables (requires configuration)

### Configuration

- **config/base_config.py**: Main configuration including platform selection, keywords, login type, proxy settings
- **config/{platform}_config.py**: Platform-specific settings
- **config/db_config.py**: Database connection settings

### Key Features

- QR code and phone login support
- Cookie-based session persistence
- IP proxy pool support
- CDP (Chrome DevTools Protocol) mode for enhanced anti-detection
- Comment crawling with word cloud generation
- Async architecture for performance

### Login Methods

Configure via LOGIN_TYPE in base_config.py:
- `qrcode`: QR code scanning (default)
- `phone`: Phone number login
- `cookie`: Use existing cookies

### Proxy Configuration

Enable IP_PROXY_ENABLE in base_config.py and configure:
- IP_PROXY_PROVIDER_NAME: "kuaidaili" | "wandouhttp"
- IP_PROXY_POOL_COUNT: Number of proxy IPs to use

### Feishu (Lark) Multi-dimensional Table Configuration

To use Feishu storage, configure the following in `config/base_config.py`:

```python
# Feishu App Credentials (required)
FEISHU_APP_ID = "your_app_id"           # Feishu App ID
FEISHU_APP_SECRET = "your_app_secret"   # Feishu App Secret

# Feishu Multi-dimensional Table Configuration (required)
FEISHU_BITABLE_APP_TOKEN = "your_bitable_app_token"  # Multi-dimensional table app_token
FEISHU_CONTENT_TABLE_ID = "your_content_table_id"    # Table ID for storing content data
FEISHU_COMMENT_TABLE_ID = "your_comment_table_id"    # Table ID for storing comment data
FEISHU_CREATOR_TABLE_ID = "your_creator_table_id"    # Table ID for storing creator data

# Optional Configuration
FEISHU_REQUEST_TIMEOUT = 30          # API request timeout in seconds (default: 30)
FEISHU_ENABLE_DEDUP = True          # Enable deduplication based on ID (default: True)
```

**Setup Steps:**
1. Create a Feishu (Lark) application and obtain App ID and App Secret
2. Create a multi-dimensional table (bitable) in Feishu and obtain the app_token
3. Create separate tables for content, comments, and creator data
4. Grant your Feishu app permission to read and write to the tables
5. Configure the table field mappings as needed (see store/feishu_store.py for field mappings)

## Important Notes

- This project is for educational and research purposes only
- Always respect target platform's terms of service and robots.txt
- Control request frequency to avoid overwhelming target platforms
- Enable HEADLESS = False in config if experiencing login issues
- Use CDP mode (ENABLE_CDP_MODE = True) for better anti-detection when needed