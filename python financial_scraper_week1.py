"""
============================================================
FINANCIAL DATA SCRAPER — WEEK 1
============================================================
What this script does:
  1. Scrapes commodity prices (Gold, Silver, Copper, Crude Oil)
  2. Scrapes Indian indices (Sensex, Nifty 50)
  3. Scrapes Global indices (Nasdaq, S&P 500, Dow Jones)
  4. Accepts share name as user input → fetches live price & info
  5. Saves everything to CSV with timestamp

HOW TO RUN:
  Step 1: Install dependencies
          pip install yfinance requests beautifulsoup4 pandas openpyxl

  Step 2: Run the script
          python financial_scraper_week1.py

Author  : Built for Satyakaam Ravikanti
Version : 1.0 (Week 1)
============================================================
"""

import yfinance as yf
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
import time
import csv

# ============================================================
# CONFIGURATION — Edit these as needed
# ============================================================

# Output folder where CSV files will be saved
OUTPUT_FOLDER = "financial_data"

# CSV filename — one file per day
CSV_FILENAME  = f"market_data_{datetime.now().strftime('%Y-%m-%d')}.csv"

# ── COMMODITY SYMBOLS (Yahoo Finance format) ─────────────
COMMODITIES = {
    "Gold"     : "GC=F",   # Gold Futures
    "Silver"   : "SI=F",   # Silver Futures
    "Copper"   : "HG=F",   # Copper Futures
    "Crude Oil": "CL=F",   # Crude Oil WTI Futures
    "Natural Gas": "NG=F", # Natural Gas Futures
}

# ── INDICES SYMBOLS (Yahoo Finance format) ────────────────
INDICES = {
    # Indian Indices
    "Sensex"   : "^BSESN",  # BSE Sensex
    "Nifty 50" : "^NSEI",   # NSE Nifty 50
    "Nifty Bank": "^NSEBANK",# Bank Nifty
    # Global Indices
    "Nasdaq"   : "^IXIC",   # Nasdaq Composite
    "S&P 500"  : "^GSPC",   # S&P 500
    "Dow Jones": "^DJI",    # Dow Jones Industrial
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def create_output_folder():
    """Create output folder if it doesn't exist"""
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"📁 Created output folder: {OUTPUT_FOLDER}")


def get_current_timestamp():
    """Returns current date and time as string"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_usd_to_inr():
    """Fetches live USD to INR exchange rate from Yahoo Finance"""
    try:
        ticker = yf.Ticker("USDINR=X")
        info   = ticker.info
        rate   = info.get("regularMarketPrice") or info.get("currentPrice")
        if rate:
            print(f"\n💱 USD to INR rate: ₹{rate:.2f}")
            return rate
        return 85.0  # fallback rate if fetch fails
    except:
        print("⚠️  Could not fetch exchange rate, using fallback ₹85.00")
        return 85.0


def fetch_price_from_yahoo(symbol, name):
    """
    Fetches live price data for a given Yahoo Finance symbol.

    Returns a dict with:
      - name, symbol, current_price, previous_close,
        change, change_pct, currency, timestamp
    """
    try:
        ticker = yf.Ticker(symbol)
        info   = ticker.info

        current_price   = info.get("regularMarketPrice")     or \
                          info.get("currentPrice")            or \
                          info.get("navPrice")                or None

        previous_close  = info.get("regularMarketPreviousClose") or \
                          info.get("previousClose")               or None

        currency        = info.get("currency", "INR")

        # Calculate change
        change      = None
        change_pct  = None
        if current_price and previous_close:
            change     = round(current_price - previous_close, 2)
            change_pct = round((change / previous_close) * 100, 2)

        # Direction arrow for display
        arrow = "▲" if change and change > 0 else "▼" if change and change < 0 else "→"

        return {
            "Type"           : "N/A",          # Will be set by caller
            "Name"           : name,
            "Symbol"         : symbol,
            "Current Price"  : current_price,
            "Previous Close" : previous_close,
            "Change"         : change,
            "Change %"       : change_pct,
            "Direction"      : arrow,
            "Currency"       : currency,
            "Timestamp"      : get_current_timestamp(),
            "Status"         : "✅ Success"
        }

    except Exception as e:
        return {
            "Type"           : "N/A",
            "Name"           : name,
            "Symbol"         : symbol,
            "Current Price"  : None,
            "Previous Close" : None,
            "Change"         : None,
            "Change %"       : None,
            "Direction"      : "?",
            "Currency"       : None,
            "Timestamp"      : get_current_timestamp(),
            "Status"         : f"❌ Error: {str(e)}"
        }


def search_share_symbol(share_name):
    """
    Searches for a stock symbol by company name.
    Tries Yahoo Finance search API to find the right symbol.

    Returns symbol string if found, None otherwise.
    """
    try:
        # Yahoo Finance search endpoint
        search_url = f"https://query2.finance.yahoo.com/v1/finance/search?q={share_name}&quotesCount=5&newsCount=0"
        headers    = {"User-Agent": "Mozilla/5.0"}
        response   = requests.get(search_url, headers=headers, timeout=10)

        if response.status_code == 200:
            data   = response.json()
            quotes = data.get("quotes", [])

            if quotes:
                print(f"\n🔍 Found {len(quotes)} result(s) for '{share_name}':")
                for i, q in enumerate(quotes[:5]):
                    print(f"  [{i+1}] {q.get('shortname', q.get('longname', 'N/A'))} "
                          f"— Symbol: {q.get('symbol')} "
                          f"— Exchange: {q.get('exchange', 'N/A')}")

                # Ask user to pick
                choice = input("\nEnter number to select (or press Enter for #1): ").strip()
                idx    = int(choice) - 1 if choice.isdigit() else 0
                idx    = max(0, min(idx, len(quotes) - 1))

                selected = quotes[idx]
                print(f"✅ Selected: {selected.get('shortname', selected.get('longname'))} "
                      f"({selected.get('symbol')})")
                return selected.get("symbol")

        print(f"⚠️  No results found for '{share_name}'")
        return None

    except Exception as e:
        print(f"❌ Search failed: {e}")
        return None


def fetch_share_details(symbol, share_name):
    """
    Fetches detailed share information including
    price, 52-week high/low, market cap, PE ratio etc.
    """
    try:
        ticker = yf.Ticker(symbol)
        info   = ticker.info

        current_price  = info.get("regularMarketPrice") or info.get("currentPrice")
        previous_close = info.get("regularMarketPreviousClose") or info.get("previousClose")
        change         = round(current_price - previous_close, 2) if current_price and previous_close else None
        change_pct     = round((change / previous_close) * 100, 2) if change and previous_close else None

        return {
            "Type"            : "Share",
            "Name"            : info.get("longName", share_name),
            "Symbol"          : symbol,
            "Current Price"   : current_price,
            "Previous Close"  : previous_close,
            "Change"          : change,
            "Change %"        : change_pct,
            "Direction"       : "▲" if change and change > 0 else "▼" if change and change < 0 else "→",
            "Currency"        : info.get("currency", "INR"),
            "52W High"        : info.get("fiftyTwoWeekHigh"),
            "52W Low"         : info.get("fiftyTwoWeekLow"),
            "Market Cap"      : info.get("marketCap"),
            "PE Ratio"        : info.get("trailingPE"),
            "EPS"             : info.get("trailingEps"),
            "Volume"          : info.get("regularMarketVolume"),
            "Avg Volume"      : info.get("averageVolume"),
            "Sector"          : info.get("sector", "N/A"),
            "Industry"        : info.get("industry", "N/A"),
            "Exchange"        : info.get("exchange", "N/A"),
            "Timestamp"       : get_current_timestamp(),
            "Status"          : "✅ Success"
        }

    except Exception as e:
        return {
            "Type"    : "Share",
            "Name"    : share_name,
            "Symbol"  : symbol,
            "Status"  : f"❌ Error: {str(e)}",
            "Timestamp": get_current_timestamp()
        }


def display_result(data, category):
    """Pretty prints a single result to terminal"""
    status        = data.get("Status", "")
    name          = data.get("Name", "N/A")
    price         = data.get("Current Price")
    change        = data.get("Change")
    chpct         = data.get("Change %")
    arrow         = data.get("Direction", "")
    curr          = data.get("Currency", "")
    timestamp_str = data.get("Timestamp", "")

    # Define all variables before use
    price_str  = f"{curr} {price:,.2f}" if price else "N/A"
    change_str = f"{arrow} {change:+.2f} ({chpct:+.2f}%)" if change else ""

    if "Success" in status:
        print(f"  ✅  {name:<30} {price_str:<20} {change_str:<25} 🕒 {timestamp_str}")
    else:
        print(f"  ❌  {name:<30} {status}")

def save_to_csv(all_data, filepath):
    """
    Saves all scraped data to a CSV file.
    Appends to existing file if it exists (for multiple runs per day).
    """
    if not all_data:
        print("⚠️  No data to save.")
        return

    # Convert to DataFrame
    df = pd.DataFrame(all_data)

    # Reorder key columns first
    priority_cols = [
        "Type", "Name", "Symbol", "Current Price",
        "Previous Close", "Change", "Change %",
        "Direction", "Currency", "Timestamp", "Status"
    ]
    other_cols = [c for c in df.columns if c not in priority_cols]
    df = df[priority_cols + other_cols]

    # Append to existing file or create new
    file_exists = os.path.exists(filepath)
    df.to_csv(filepath, mode='a', header=not file_exists, index=False)

    print(f"\n💾 Data saved to: {filepath}")
    print(f"   Total rows saved: {len(df)}")


# ============================================================
# MAIN SCRAPING FUNCTIONS
# ============================================================

def scrape_commodities():
    """Scrapes all commodity prices and converts to INR"""
    print("\n" + "="*60)
    print("📦  COMMODITIES")
    print("="*60)

    # Fetch live USD to INR rate first
    usd_to_inr = get_usd_to_inr()

    results = []
    for name, symbol in COMMODITIES.items():
        data         = fetch_price_from_yahoo(symbol, name)
        data["Type"] = "Commodity"

        # Convert USD prices to INR
        if data.get("Current Price") and data.get("Currency") == "USD":
            data["Current Price"]  = round(data["Current Price"]  * usd_to_inr, 2)
            data["Previous Close"] = round(data["Previous Close"] * usd_to_inr, 2) if data.get("Previous Close") else None
            data["Change"]         = round(data["Change"]         * usd_to_inr, 2) if data.get("Change")         else None
            data["Currency"]       = "INR"
            # Recalculate Change % after conversion
            if data["Change"] and data["Previous Close"]:
                data["Change %"] = round((data["Change"] / data["Previous Close"]) * 100, 2)

        # Gold is priced per troy ounce (31.1g) — convert to per 10 grams
        if name == "Gold":
            TROY_OUNCE_TO_10G = (1 / 31.1035) * 10  # 1 troy ounce = 31.1035 grams
            data["Current Price"]  = round(data["Current Price"]  * TROY_OUNCE_TO_10G, 2) if data.get("Current Price")  else None
            data["Previous Close"] = round(data["Previous Close"] * TROY_OUNCE_TO_10G, 2) if data.get("Previous Close") else None
            data["Change"]         = round(data["Change"]         * TROY_OUNCE_TO_10G, 2) if data.get("Change")         else None
            data["Name"]           = "Gold (per 10g)"
            # Recalculate Change % after 10g conversion
            if data["Change"] and data["Previous Close"]:
                data["Change %"] = round((data["Change"] / data["Previous Close"]) * 100, 2)

        display_result(data, "Commodity")
        results.append(data)
        time.sleep(0.5)

    return results


def scrape_indices():
    """Scrapes all market indices"""
    print("\n" + "="*60)
    print("📈  MARKET INDICES")
    print("="*60)

    results = []
    for name, symbol in INDICES.items():
        data         = fetch_price_from_yahoo(symbol, name)
        data["Type"] = "Index"
        display_result(data, "Index")
        results.append(data)
        time.sleep(0.5)

    return results


def scrape_user_share():
    """
    Accepts share name from user input,
    searches for it and fetches detailed info.
    """
    print("\n" + "="*60)
    print("🏢  SHARE LOOKUP")
    print("="*60)

    results = []
    while True:
        share_input = input("\nEnter share/company name (or 'done' to finish): ").strip()

        if share_input.lower() in ['done', 'exit', 'quit', '']:
            break

        print(f"\n🔍 Searching for '{share_input}'...")

        # Search for symbol
        symbol = search_share_symbol(share_input)

        if symbol:
            print(f"\n📊 Fetching data for {symbol}...")
            data = fetch_share_details(symbol, share_input)
            results.append(data)

            # Display detailed info
            print(f"\n  📌 {data.get('Name', share_input)}")
            print(f"     Price     : {data.get('Currency','')} {data.get('Current Price', 'N/A')}")
            print(f"     Change    : {data.get('Direction','')} {data.get('Change', 'N/A')} ({data.get('Change %', 'N/A')}%)")
            print(f"     52W High  : {data.get('52W High', 'N/A')}")
            print(f"     52W Low   : {data.get('52W Low', 'N/A')}")
            print(f"     Market Cap: {data.get('Market Cap', 'N/A')}")
            print(f"     PE Ratio  : {data.get('PE Ratio', 'N/A')}")
            print(f"     Sector    : {data.get('Sector', 'N/A')}")
            print(f"     Industry  : {data.get('Industry', 'N/A')}")
        else:
            print(f"⚠️  Could not find '{share_input}'. Try a different name.")

        another = input("\nSearch another share? (y/n): ").strip().lower()
        if another != 'y':
            break

    return results


# ============================================================
# MAIN FUNCTION
# ============================================================

def main():
    print("\n" + "🌟"*30)
    print("   FINANCIAL DATA SCRAPER — WEEK 1")
    print("   Powered by Yahoo Finance + Python")
    print("🌟"*30)
    print(f"\n⏰  Run started at: {get_current_timestamp()}")

    # Create output folder
    create_output_folder()
    output_path = os.path.join(OUTPUT_FOLDER, CSV_FILENAME)

    all_data = []

    # ── STEP 1: Scrape Commodities ──
    commodity_data = scrape_commodities()
    all_data.extend(commodity_data)

    # ── STEP 2: Scrape Indices ──
    indices_data = scrape_indices()
    all_data.extend(indices_data)

    # ── STEP 3: User Share Input ──
    share_data = scrape_user_share()
    all_data.extend(share_data)

    # ── STEP 4: Save to CSV ──
    save_to_csv(all_data, output_path)

    # ── SUMMARY ──
    print("\n" + "="*60)
    print("📊  SUMMARY")
    print("="*60)
    print(f"  Commodities scraped : {len(commodity_data)}")
    print(f"  Indices scraped     : {len(indices_data)}")
    print(f"  Shares looked up    : {len(share_data)}")
    print(f"  Total records       : {len(all_data)}")
    print(f"  Saved to            : {output_path}")
    print(f"\n⏰  Run completed at: {get_current_timestamp()}")
    print("\n✅  Week 1 Complete! Come back for Week 2 — Automation & Scheduling!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()