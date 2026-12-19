import os
import re
import time
import html
import logging
import urllib.request
import urllib.parse
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("radar")


def make_pattern(words):
    return re.compile("|".join(re.escape(w.lower()) for w in words), re.IGNORECASE)


CITY_RE = make_pattern(config.CITY_KEYWORDS)
DANGER_RE = make_pattern(config.DANGER_KEYWORDS)
STOP_RE = make_pattern(config.STOP_WORDS) if config.STOP_WORDS else None


def should_forward(text):
    if not text:
        return False
    if STOP_RE and STOP_RE.search(text):
        return False
    if not CITY_RE.search(text):
        return False
    if config.REQUIRE_DANGER and not DANGER_RE.search(text):
        return False
    return True


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def parse_messages(page):
    """Возвращает список (id, text) из страницы t.me/s/<канал>."""
    result = []
    blocks = page.split("tgme_widget_message_wrap")[1:]
    for b in blocks:
        m = re.search(r'data-post="[^"/]+/(\d+)"', b)
        if not m:
            continue
        msg_id = int(m.group(1))
        t = re.search(
            r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', b, re.S
        )
        text = ""
        if t:
            raw = re.sub(r"<br\s*/?>", "\n", t.group(1))
            raw = re.sub(r"<[^>]+>", "", raw)
            text = html.unescape(raw).strip()
        result.append((msg_id, text))
    return result


def send(text):
    url = f"https://api.telegram.org/bot{config.BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode(
        {
            "chat_id": config.TARGET_CHANNEL,
            "text": text,
            "disable_web_page_preview": "true",
        }
    ).encode()
    with urllib.request.urlopen(url, data=data, timeout=20) as r:
        resp = json.loads(r.read().decode())
    if not resp.get("ok"):
        raise RuntimeError(resp)


class PingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"ok")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


def start_ping_server():
    """Мини-сервер для Render Web Service: отвечает 'ok' на запросы-будильники."""
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), PingHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.info("Ping-сервер на порту %s", port)


def main():
    start_ping_server()
    source = config.SOURCE_CHANNEL
    page_url = f"https://t.me/s/{source}"
    last_id = None
    log.info("Слежу за %s, пересылаю в %s", source, config.TARGET_CHANNEL)

    while True:
        try:
            msgs = parse_messages(http_get(page_url))
            if msgs:
                if last_id is None:
                    # первый запуск: старое не пересылаем
                    last_id = max(i for i, _ in msgs)
                    log.info("Старт с сообщения #%s", last_id)
                else:
                    for msg_id, text in sorted(msgs):
                        if msg_id <= last_id:
                            continue
                        last_id = max(last_id, msg_id)
                        if should_forward(text):
                            footer = ""
                            if config.ADD_SOURCE:
                                footer = f"\n\n📡 https://t.me/{source}/{msg_id}"
                            send(text + footer)
                            log.info("Переслано #%s: %s", msg_id, text[:80].replace("\n", " "))
        except Exception as e:
            log.error("Ошибка: %s", e)
        time.sleep(config.POLL_SECONDS)


if __name__ == "__main__":
    main()
