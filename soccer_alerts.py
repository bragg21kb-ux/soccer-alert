"""
Soccer Blowout Alert
Notifies you when a live match hits minute >= 70 with a goal
differential of 2+.

SETUP (5 min):
1. Get a free API-Football key:
   - Go to https://dashboard.api-football.com/register
   - Sign up (free plan = 100 requests/day)
   - Copy your API key from the dashboard

2. Set up ntfy for free push notifications:
   - Install the "ntfy" app (iOS/Android) or just use a browser at ntfy.sh
   - Pick a private topic name (e.g. "soccer-alerts-yourname-8821")
   - Subscribe to that topic in the app
   - Put the same topic name below

3. Fill in API_KEY and NTFY_TOPIC below.

4. Run it:
   pip install requests
   python soccer_alerts.py

   It polls every 5 minutes while there are live matches. Leave it
   running in a terminal, or set it up as a cron/background task.
"""

import os
import requests
import time
from datetime import datetime

# ---- CONFIG ----
# API_KEY and NTFY_TOPIC are read from environment variables.
# Locally: set them in your shell before running, e.g.
#   export API_KEY="your_key_here"
#   export NTFY_TOPIC="your_topic_here"
# On Railway: add them under Project -> Variables.
API_KEY = os.environ.get("API_KEY")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC")
MIN_MINUTE = 70
MIN_DIFFERENTIAL = 2
POLL_SECONDS = 480  # 8 minutes
ACTIVE_START_HOUR = 10  # 10am, local system time
ACTIVE_END_HOUR = 22    # 10pm, local system time

if not API_KEY or not NTFY_TOPIC:
    raise SystemExit(
        "Missing API_KEY or NTFY_TOPIC environment variable. "
        "Set them before running (see comments above)."
    )

API_URL = "https://v3.football.api-sports.io/fixtures"
HEADERS = {"x-apisports-key": API_KEY}

already_alerted = set()


def get_live_matches():
    params = {"live": "all"}
    resp = requests.get(API_URL, headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json().get("response", [])


def send_notification(title, message):
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": "high", "Tags": "soccer"},
        timeout=10,
    )


def check_matches():
    matches = get_live_matches()
    for m in matches:
        fixture_id = m["fixture"]["id"]
        minute = m["fixture"]["status"]["elapsed"] or 0
        home = m["teams"]["home"]["name"]
        away = m["teams"]["away"]["name"]
        home_goals = m["goals"]["home"] or 0
        away_goals = m["goals"]["away"] or 0
        diff = abs(home_goals - away_goals)

        if minute >= MIN_MINUTE and diff >= MIN_DIFFERENTIAL:
            if fixture_id not in already_alerted:
                title = "Blowout Alert"
                message = f"{home} {home_goals} - {away_goals} {away} ({minute}')"
                send_notification(title, message)
                already_alerted.add(fixture_id)
                print(f"Alert sent: {message}")


def is_active_now():
    hour = datetime.now().hour
    return ACTIVE_START_HOUR <= hour < ACTIVE_END_HOUR


def main():
    print(f"Soccer blowout alert running. Checking every "
          f"{POLL_SECONDS // 60} minutes, between "
          f"{ACTIVE_START_HOUR}:00 and {ACTIVE_END_HOUR}:00 local time...")
    while True:
        if is_active_now():
            try:
                check_matches()
            except Exception as e:
                print(f"Error: {e}")
            time.sleep(POLL_SECONDS)
        else:
            print("Outside active hours, sleeping until next check...")
            time.sleep(600)  # check every 10 min whether we're back in window


if __name__ == "__main__":
    main()
