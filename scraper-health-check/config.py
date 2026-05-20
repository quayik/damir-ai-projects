import os
from urllib.parse import urlparse as _urlparse
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────────────────────
#  Scraper Health Check Bot – Configuration
#  Copy .env.example to .env and fill in your values,
#  then run:  python main.py
# ─────────────────────────────────────────────────────────────

# --- Telegram ---
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID   = os.environ["TELEGRAM_CHAT_ID"]

# --- Target ---
TARGET_URL = os.getenv("TARGET_URL", "https://your-site.com")
BASE_URL   = f"{_urlparse(TARGET_URL).scheme}://{_urlparse(TARGET_URL).netloc}"

# --- Browser ---
# True  → runs silently in the background (recommended)
# False → opens a visible browser window so you can watch it work
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
