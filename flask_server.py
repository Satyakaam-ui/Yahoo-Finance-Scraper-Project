"""
============================================================
FLASK SERVER — Financial Data Receiver
============================================================
What this does:
  1. Runs a local server on localhost:5000
  2. Receives financial data from Tampermonkey JS script
  3. Saves data to CSV with timestamp
  4. Shows live incoming data in terminal
  5. Provides a simple status page at localhost:5000

HOW TO RUN:
  Step 1: Install Flask
          pip install flask flask-cors

  Step 2: Run this server
          python flask_server.py

  Step 3: Keep this running while browser scrapes Moneycontrol

============================================================
"""

from flask      import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import csv
import os
import json
from datetime import datetime

# ============================================================
# SETUP
# ============================================================
app         = Flask(__name__)
CORS(app)   # Allow browser requests from any origin

OUTPUT_FOLDER = "financial_data"
CSV_FILE      = os.path.join(OUTPUT_FOLDER, f"moneycontrol_{datetime.now().strftime('%Y-%m-%d')}.csv")

# In-memory store for latest data (for status page)
latest_data = {
    "commodities" : [],
    "indices"     : [],
    "last_updated": None
}

# ============================================================
# CSV HELPERS
# ============================================================
def ensure_output_folder():
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"📁 Created folder: {OUTPUT_FOLDER}")

def save_to_csv(records):
    """Saves list of records to CSV — appends if file exists"""
    ensure_output_folder()
    if not records:
        return

    file_exists = os.path.exists(CSV_FILE)
    fieldnames  = records[0].keys()

    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(records)

    print(f"💾 Saved {len(records)} records to {CSV_FILE}")


# ============================================================
# ROUTES
# ============================================================

# ── STATUS PAGE (open in browser to see live data) ─────────
@app.route('/')
def status_page():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Financial Data Server</title>
        <meta http-equiv="refresh" content="10">
        <style>
            body { font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; padding: 30px; }
            h1   { color: #38bdf8; }
            h2   { color: #7dd3fc; border-bottom: 1px solid #334155; padding-bottom: 8px; }
            .card { background: #1e293b; border-radius: 10px; padding: 16px; margin: 10px 0; }
            .up   { color: #4ade80; }
            .down { color: #f87171; }
            .ts   { color: #94a3b8; font-size: 12px; }
            table { width: 100%; border-collapse: collapse; }
            th    { background: #334155; padding: 8px; text-align: left; }
            td    { padding: 8px; border-bottom: 1px solid #334155; }
            .badge { background: #0ea5e9; color: white; padding: 3px 10px; border-radius: 20px; font-size: 12px; }
        </style>
    </head>
    <body>
        <h1>📊 Financial Data Server <span class="badge">LIVE</span></h1>
        <p class="ts">🔄 Auto-refreshes every 10 seconds | Last updated: {{ last_updated }}</p>

        <h2>📦 Commodities</h2>
        {% if commodities %}
        <table>
            <tr><th>Name</th><th>Price (INR)</th><th>Change</th><th>Change %</th><th>Time</th></tr>
            {% for item in commodities %}
            <tr>
                <td>{{ item.name }}</td>
                <td>₹ {{ item.price }}</td>
                <td class="{{ 'up' if item.change and item.change > 0 else 'down' }}">
                    {{ item.change }}
                </td>
                <td class="{{ 'up' if item.change_pct and item.change_pct > 0 else 'down' }}">
                    {{ item.change_pct }}%
                </td>
                <td class="ts">{{ item.timestamp }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <div class="card">⏳ Waiting for data from browser...</div>
        {% endif %}

        <h2>📈 Market Indices</h2>
        {% if indices %}
        <table>
            <tr><th>Name</th><th>Value</th><th>Change</th><th>Change %</th><th>Time</th></tr>
            {% for item in indices %}
            <tr>
                <td>{{ item.name }}</td>
                <td>{{ item.price }}</td>
                <td class="{{ 'up' if item.change and item.change > 0 else 'down' }}">
                    {{ item.change }}
                </td>
                <td class="{{ 'up' if item.change_pct and item.change_pct > 0 else 'down' }}">
                    {{ item.change_pct }}%
                </td>
                <td class="ts">{{ item.timestamp }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <div class="card">⏳ Waiting for data from browser...</div>
        {% endif %}
    </body>
    </html>
    """
    return render_template_string(
        html,
        commodities  = latest_data["commodities"],
        indices      = latest_data["indices"],
        last_updated = latest_data["last_updated"] or "No data yet"
    )


# ── RECEIVE DATA FROM TAMPERMONKEY ──────────────────────────
@app.route('/receive', methods=['POST'])
def receive_data():
    """
    Tampermonkey sends JSON data here.
    Expected format:
    {
        "type"     : "commodity" or "index",
        "name"     : "Gold",
        "price"    : 140745.50,
        "change"   : -3812.30,
        "change_pct": -2.63,
        "currency" : "INR",
        "timestamp": "2026-05-16 12:34:24"
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data received"}), 400

        # Handle both single record and list of records
        records = data if isinstance(data, list) else [data]

        # Add server-side timestamp if missing
        for record in records:
            if "timestamp" not in record:
                record["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Save to CSV
        save_to_csv(records)

        # Update in-memory store for status page
        for record in records:
            item = {
                "name"      : record.get("name", "N/A"),
                "price"     : f"{record.get('price', 0):,.2f}" if record.get("price") else "N/A",
                "change"    : record.get("change"),
                "change_pct": record.get("change_pct"),
                "timestamp" : record.get("timestamp")
            }
            if record.get("type") == "commodity":
                # Update existing or add new
                existing = next((x for x in latest_data["commodities"] if x["name"] == item["name"]), None)
                if existing:
                    existing.update(item)
                else:
                    latest_data["commodities"].append(item)
            elif record.get("type") == "index":
                existing = next((x for x in latest_data["indices"] if x["name"] == item["name"]), None)
                if existing:
                    existing.update(item)
                else:
                    latest_data["indices"].append(item)

        latest_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Print to terminal
        for record in records:
            name      = record.get("name", "N/A")
            price     = record.get("price")
            change    = record.get("change")
            chpct     = record.get("change_pct")
            rtype     = record.get("type", "").upper()
            timestamp = record.get("timestamp")
            arrow     = "▲" if change and change > 0 else "▼" if change and change < 0 else "→"
            color     = "✅"

            price_str  = f"INR {price:,.2f}" if price else "N/A"
            change_str = f"{arrow} {change:+.2f} ({chpct:+.2f}%)" if change else ""

            print(f"  {color} [{rtype:<10}] {name:<25} {price_str:<20} {change_str:<25} 🕒 {timestamp}")

        return jsonify({
            "status" : "success",
            "message": f"{len(records)} record(s) received",
            "saved_to": CSV_FILE
        }), 200

    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ── HEALTH CHECK ────────────────────────────────────────────
@app.route('/ping')
def ping():
    """Simple health check — Tampermonkey calls this to verify server is running"""
    return jsonify({
        "status"   : "running",
        "message"  : "Flask server is alive!",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }), 200


# ── GET LATEST DATA (optional, for debugging) ───────────────
@app.route('/latest')
def get_latest():
    """Returns latest data as JSON"""
    return jsonify(latest_data), 200


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    ensure_output_folder()

    print("\n" + "🌟" * 30)
    print("   FINANCIAL DATA FLASK SERVER")
    print("   Waiting for data from Tampermonkey...")
    print("🌟" * 30)
    print(f"\n✅  Server starting on: http://localhost:5000")
    print(f"📊  Status page:        http://localhost:5000")
    print(f"📥  Data endpoint:      http://localhost:5000/receive")
    print(f"🏓  Health check:       http://localhost:5000/ping")
    print(f"💾  Saving CSV to:      {CSV_FILE}")
    print(f"\n⏳  Waiting for Moneycontrol data from browser...\n")

    app.run(
        host  = 'localhost',
        port  = 5000,
        debug = False   # Set True if you want detailed error logs
    )
