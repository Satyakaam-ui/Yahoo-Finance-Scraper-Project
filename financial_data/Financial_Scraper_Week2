"""
============================================================
FINANCIAL DATA SCRAPER — WEEK 2
============================================================
New in Week 2:
  1. Auto-runs every day at 9:30 AM automatically
  2. Stores price history in SQLite database
  3. Price change alerts — 1% threshold for Gold and Indices
  4. Shows 7-day trend for each instrument
  5. Compares today vs yesterday automatically

HOW TO RUN:
  Step 1: Install dependencies
          pip install yfinance pandas apscheduler

  Step 2: Run once — it schedules itself!
          python financial_scraper_week2.py

  Step 3: Keep the terminal open — it auto-runs at 9:30 AM daily
          (You can minimize it, just don't close it)

============================================================
"""

import yfinance as yf
import pandas as pd
import sqlite3
import os
import time
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.blocking import BlockingScheduler

# ============================================================
# CONFIGURATION
# ============================================================
OUTPUT_FOLDER   = "financial_data"
DB_FILE         = os.path.join(OUTPUT_FOLDER, "financial_history.db")
LOG_FILE        = os.path.join(OUTPUT_FOLDER, "scraper.log")

# Alert threshold — 1% for both Gold and Indices
ALERT_THRESHOLD = 1.0

# Schedule time — 9:30 AM daily
SCHEDULE_HOUR   = 9
SCHEDULE_MINUTE = 30

# ── COMMODITY SYMBOLS ─────────────────────────────────────
COMMODITIES = {
    "Gold (10g)"  : "GC=F",
    "Silver"      : "SI=F",
    "Copper"      : "HG=F",
    "Crude Oil"   : "CL=F",
    "Natural Gas" : "NG=F",
}

# ── INDICES SYMBOLS ───────────────────────────────────────
INDICES = {
    "Sensex"    : "^BSESN",
    "Nifty 50"  : "^NSEI",
    "Nifty Bank": "^NSEBANK",
    "Nasdaq"    : "^IXIC",
    "S&P 500"   : "^GSPC",
    "Dow Jones" : "^DJI",
}

# ============================================================
# LOGGING SETUP
# Logs everything to file + shows in terminal
# ============================================================
def setup_logging():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    logging.basicConfig(
        level   = logging.INFO,
        format  = '%(asctime)s | %(levelname)s | %(message)s',
        handlers= [
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler()
        ]
    )

def log(msg):
    logging.info(msg)

def log_alert(msg):
    logging.warning(f"🚨 ALERT: {msg}")


# ============================================================
# DATABASE SETUP
# SQLite stores all historical price data
# ============================================================
def init_database():
    """Creates database and tables if they don't exist"""
    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()

    # Main prices table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS prices (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            date           TEXT NOT NULL,
            time           TEXT NOT NULL,
            type           TEXT NOT NULL,
            name           TEXT NOT NULL,
            symbol         TEXT,
            current_price  REAL,
            previous_close REAL,
            change         REAL,
            change_pct     REAL,
            currency       TEXT,
            created_at     TEXT NOT NULL
        )
    ''')

    # Alerts table — stores triggered alerts
    cur.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            date       TEXT NOT NULL,
            name       TEXT NOT NULL,
            change_pct REAL,
            direction  TEXT,
            message    TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    conn.commit()
    conn.close()
    log(f"✅ Database ready: {DB_FILE}")


def save_to_database(records):
    """Saves list of price records to SQLite database"""
    if not records:
        return

    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()
    now  = datetime.now()

    for r in records:
        cur.execute('''
            INSERT INTO prices
            (date, time, type, name, symbol, current_price,
             previous_close, change, change_pct, currency, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            r.get("type", ""),
            r.get("name", ""),
            r.get("symbol", ""),
            r.get("current_price"),
            r.get("previous_close"),
            r.get("change"),
            r.get("change_pct"),
            r.get("currency", "INR"),
            now.strftime("%Y-%m-%d %H:%M:%S")
        ))

    conn.commit()
    conn.close()
    log(f"💾 Saved {len(records)} records to database")


def save_alert_to_database(name, change_pct, direction, message):
    """Saves triggered alert to database"""
    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()
    now  = datetime.now()

    cur.execute('''
        INSERT INTO alerts (date, name, change_pct, direction, message, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        now.strftime("%Y-%m-%d"),
        name,
        change_pct,
        direction,
        message,
        now.strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


def get_yesterday_price(name):
    """Fetches yesterday's price from database for comparison"""
    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()

    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    cur.execute('''
        SELECT current_price FROM prices
        WHERE name = ? AND date = ?
        ORDER BY created_at DESC LIMIT 1
    ''', (name, yesterday))

    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_7day_trend(name):
    """
    Fetches last 7 days of prices for a given instrument.
    Returns list of (date, price) tuples.
    """
    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()

    seven_days_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

    cur.execute('''
        SELECT date, current_price FROM prices
        WHERE name = ? AND date >= ?
        ORDER BY date ASC
    ''', (name, seven_days_ago))

    rows = cur.fetchall()
    conn.close()
    return rows


# ============================================================
# HELPER FUNCTIONS
# ============================================================
def get_usd_to_inr():
    """Fetches live USD to INR exchange rate"""
    try:
        ticker = yf.Ticker("USDINR=X")
        info   = ticker.info
        rate   = info.get("regularMarketPrice") or info.get("currentPrice")
        if rate:
            log(f"💱 USD to INR rate: ₹{rate:.2f}")
            return rate
        return 85.0
    except:
        log("⚠️ Could not fetch exchange rate, using fallback ₹85.00")
        return 85.0


def fetch_price(symbol, name):
    """Fetches price data from Yahoo Finance"""
    try:
        ticker = yf.Ticker(symbol)
        info   = ticker.info

        current_price  = info.get("regularMarketPrice") or info.get("currentPrice")
        previous_close = info.get("regularMarketPreviousClose") or info.get("previousClose")
        currency       = info.get("currency", "INR")

        change     = round(current_price - previous_close, 2) if current_price and previous_close else None
        change_pct = round((change / previous_close) * 100, 2) if change and previous_close else None

        return {
            "name"          : name,
            "symbol"        : symbol,
            "current_price" : current_price,
            "previous_close": previous_close,
            "change"        : change,
            "change_pct"    : change_pct,
            "currency"      : currency,
        }
    except Exception as e:
        log(f"❌ Error fetching {name}: {e}")
        return {
            "name"         : name,
            "symbol"       : symbol,
            "current_price": None,
            "change_pct"   : None,
            "currency"     : "N/A",
        }


def display_trend(trend_data):
    """Shows a simple ASCII trend line"""
    if len(trend_data) < 2:
        return "Not enough data yet"

    prices = [row[1] for row in trend_data if row[1]]
    if not prices:
        return "No data"

    # Simple up/down trend arrows
    trend_str = ""
    for i in range(1, len(prices)):
        if prices[i] > prices[i-1]:
            trend_str += "↑"
        elif prices[i] < prices[i-1]:
            trend_str += "↓"
        else:
            trend_str += "→"

    first_price = prices[0]
    last_price  = prices[-1]
    total_chg   = round(((last_price - first_price) / first_price) * 100, 2)
    direction   = "▲" if total_chg > 0 else "▼"

    return f"{trend_str}  ({direction} {total_chg:+.2f}% over {len(prices)} days)"


# ============================================================
# ALERT SYSTEM
# ============================================================
def check_and_trigger_alerts(name, change_pct, instrument_type):
    """
    Checks if price change exceeds 1% threshold.
    Triggers alert if it does.
    """
    if change_pct is None:
        return

    abs_change = abs(change_pct)

    if abs_change >= ALERT_THRESHOLD:
        direction = "UP ▲" if change_pct > 0 else "DOWN ▼"
        message   = (
            f"{name} has moved {direction} by {abs_change:.2f}% today — "
            f"exceeds {ALERT_THRESHOLD}% alert threshold!"
        )

        # Print prominent alert
        print("\n" + "🚨" * 20)
        print(f"  PRICE ALERT — {instrument_type.upper()}")
        print(f"  {message}")
        print("🚨" * 20 + "\n")

        # Log alert
        log_alert(message)

        # Save to database
        save_alert_to_database(name, change_pct, direction, message)


# ============================================================
# MAIN SCRAPING FUNCTIONS
# ============================================================
def scrape_commodities(usd_to_inr):
    """Scrapes commodities and converts to INR"""
    print("\n" + "=" * 65)
    print("📦  COMMODITIES")
    print("=" * 65)

    records = []

    for name, symbol in COMMODITIES.items():
        data            = fetch_price(symbol, name)
        data["type"]    = "commodity"

        # Convert USD to INR
        if data.get("current_price") and data.get("currency") == "USD":
            data["current_price"]  = round(data["current_price"]  * usd_to_inr, 2)
            data["previous_close"] = round(data["previous_close"] * usd_to_inr, 2) if data.get("previous_close") else None
            data["change"]         = round(data["change"]         * usd_to_inr, 2) if data.get("change")         else None
            data["currency"]       = "INR"

        # Gold per 10 grams conversion
        if "Gold" in name:
            TROY_TO_10G           = (1 / 31.1035) * 10
            data["current_price"]  = round(data["current_price"]  * TROY_TO_10G, 2) if data.get("current_price")  else None
            data["previous_close"] = round(data["previous_close"] * TROY_TO_10G, 2) if data.get("previous_close") else None
            data["change"]         = round(data["change"]         * TROY_TO_10G, 2) if data.get("change")         else None
            if data["change"] and data["previous_close"]:
                data["change_pct"] = round((data["change"] / data["previous_close"]) * 100, 2)

        # Get 7 day trend
        trend = get_7day_trend(name)

        # Display
        price     = data.get("current_price")
        change    = data.get("change")
        chpct     = data.get("change_pct")
        arrow     = "▲" if change and change > 0 else "▼" if change and change < 0 else "→"
        price_str = f"INR {price:,.2f}" if price else "N/A"
        chg_str   = f"{arrow} {change:+,.2f} ({chpct:+.2f}%)" if change else ""
        trend_str = display_trend(trend)

        print(f"\n  ✅ {name}")
        print(f"     Price : {price_str}   {chg_str}")
        print(f"     Trend : {trend_str}")
        print(f"     Time  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Check alerts
        check_and_trigger_alerts(name, chpct, "commodity")

        records.append(data)
        time.sleep(0.5)

    return records


def scrape_indices():
    """Scrapes market indices"""
    print("\n" + "=" * 65)
    print("📈  MARKET INDICES")
    print("=" * 65)

    records = []

    for name, symbol in INDICES.items():
        data         = fetch_price(symbol, name)
        data["type"] = "index"

        # Get 7 day trend
        trend = get_7day_trend(name)

        # Display
        price     = data.get("current_price")
        change    = data.get("change")
        chpct     = data.get("change_pct")
        currency  = data.get("currency", "INR")
        arrow     = "▲" if change and change > 0 else "▼" if change and change < 0 else "→"
        price_str = f"{currency} {price:,.2f}" if price else "N/A"
        chg_str   = f"{arrow} {change:+,.2f} ({chpct:+.2f}%)" if change else ""
        trend_str = display_trend(trend)

        print(f"\n  ✅ {name}")
        print(f"     Price : {price_str}   {chg_str}")
        print(f"     Trend : {trend_str}")
        print(f"     Time  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Check alerts
        check_and_trigger_alerts(name, chpct, "index")

        records.append(data)
        time.sleep(0.5)

    return records


def show_todays_alerts_summary():
    """Shows all alerts triggered today at end of run"""
    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")

    cur.execute('''
        SELECT name, change_pct, direction, message
        FROM alerts WHERE date = ?
        ORDER BY ABS(change_pct) DESC
    ''', (today,))

    rows = cur.fetchall()
    conn.close()

    if rows:
        print("\n" + "=" * 65)
        print("🚨  TODAY'S ALERTS SUMMARY")
        print("=" * 65)
        for row in rows:
            name, chpct, direction, msg = row
            print(f"  ⚠️  {name}: {direction} {chpct:+.2f}%")
    else:
        print("\n  ✅ No alerts triggered today — market movements within 1% threshold")


# ============================================================
# MAIN JOB — runs every day at 9:30 AM
# ============================================================
def daily_job():
    """
    This function runs automatically every day at 9:30 AM.
    It scrapes all data, saves to database and checks alerts.
    """
    print("\n" + "🌟" * 33)
    print("   FINANCIAL DATA SCRAPER — WEEK 2")
    print("   Daily Auto-Run at 9:30 AM")
    print("🌟" * 33)
    print(f"\n⏰  Run started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    all_records = []

    # Step 1: Get exchange rate
    usd_to_inr = get_usd_to_inr()

    # Step 2: Scrape commodities
    commodity_records = scrape_commodities(usd_to_inr)
    all_records.extend(commodity_records)

    # Step 3: Scrape indices
    index_records = scrape_indices()
    all_records.extend(index_records)

    # Step 4: Save all to database
    save_to_database(all_records)

    # Step 5: Save to CSV as well (for easy Excel viewing)
    save_to_csv(all_records)

    # Step 6: Show alerts summary
    show_todays_alerts_summary()

    # Summary
    print("\n" + "=" * 65)
    print("📊  RUN SUMMARY")
    print("=" * 65)
    print(f"  Commodities  : {len(commodity_records)}")
    print(f"  Indices      : {len(index_records)}")
    print(f"  Total records: {len(all_records)}")
    print(f"  Saved to DB  : {DB_FILE}")
    print(f"\n⏰  Run completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏳  Next run scheduled at 9:30 AM tomorrow")
    print("=" * 65 + "\n")


def save_to_csv(records):
    """Also saves to CSV for easy viewing in Excel"""
    if not records:
        return

    csv_file = os.path.join(
        OUTPUT_FOLDER,
        f"market_data_{datetime.now().strftime('%Y-%m-%d')}.csv"
    )

    df          = pd.DataFrame(records)
    file_exists = os.path.exists(csv_file)
    df.to_csv(csv_file, mode='a', header=not file_exists, index=False)
    log(f"💾 Also saved to CSV: {csv_file}")


# ============================================================
# MAIN — sets up scheduler and runs
# ============================================================
def main():
    setup_logging()
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    print("\n" + "🌟" * 33)
    print("   FINANCIAL DATA SCRAPER — WEEK 2")
    print("   Auto-Scheduler + Price History + Alerts")
    print("🌟" * 33)

    # Initialize database
    init_database()

    # ── RUN ONCE IMMEDIATELY on startup ──────────────────────
    print(f"\n🚀 Running initial scrape now...")
    daily_job()

    # ── SCHEDULE daily at 9:30 AM ────────────────────────────
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(
        daily_job,
        trigger = 'cron',
        hour    = SCHEDULE_HOUR,
        minute  = SCHEDULE_MINUTE,
        id      = 'daily_financial_scrape'
    )

    print(f"\n⏰  Scheduler started!")
    print(f"📅  Next auto-run: Tomorrow at {SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d} AM IST")
    print(f"📁  Data folder  : {OUTPUT_FOLDER}/")
    print(f"🗄️   Database     : {DB_FILE}")
    print(f"📋  Log file     : {LOG_FILE}")
    print(f"\n💡  Keep this terminal open — press Ctrl+C to stop\n")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("\n\n👋 Scheduler stopped. Goodbye!")
        scheduler.shutdown()


if __name__ == "__main__":
    main()