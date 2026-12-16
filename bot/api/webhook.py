"""Vercel: Telegram присылает сюда каждое сообщение (webhook), компьютер можно выключать.

Переменные окружения в Vercel:
  TELEGRAM_BOT_TOKEN  — токен бота;
  WEBHOOK_SECRET      — секрет, который Telegram передаёт в заголовке (чужие запросы отклоняются).
"""
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bot  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def _reply(self, code, text="ok"):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))

    def do_GET(self):
        self._reply(200, "bot is running")

    def do_POST(self):
        secret = os.environ.get("WEBHOOK_SECRET", "")
        got = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not secret or not hmac.compare_digest(secret, got):
            self._reply(403, "forbidden")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            upd = json.loads(self.rfile.read(length) or b"{}")
            bot.handle(bot.load_token(), upd)
        except Exception as exc:  # всегда 200, иначе Telegram будет слать то же обновление снова
            print("error:", exc)
        self._reply(200)
