"""
Sends you a short status message on Telegram after each run (and can be
called a 4th time per day just to report yesterday's YouTube view count).

Required GitHub secrets:
  TELEGRAM_BOT_TOKEN  - create a bot via @BotFather on Telegram (free, 1 min)
  TELEGRAM_CHAT_ID    - message your bot once, then visit
                        https://api.telegram.org/bot<TOKEN>/getUpdates
                        to read your chat id

Usage: python notify_telegram.py "message text"
"""
import os
import sys

import requests

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    resp = requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=30)
    resp.raise_for_status()


if __name__ == "__main__":
    send(sys.argv[1])
