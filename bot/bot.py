"""Телеграм-бот: сколько осталось до Нового года.

Запуск:  py bot.py
Токен берётся из переменной окружения TELEGRAM_BOT_TOKEN или из файла
token.txt рядом с этим скриптом (token.txt в git не попадает).

Команды: /start (и любое сообщение) — оба отсчёта; /newyear — до Нового года;
/christmas — до Рождества (25 декабря).
Под сообщением кнопка «🔄», которая обновляет отсчёт.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = timezone(timedelta(hours=2))  # Киев зимой: UTC+2


def load_token():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    path = os.path.join(HERE, "token.txt")
    if not token and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            token = f.read().strip()
    if not token:
        raise SystemExit("Нет токена: положите его в token.txt рядом с bot.py")
    return token


API = "https://api.telegram.org/bot{}/{}"


def call(token, method, **params):
    data = json.dumps(params).encode("utf-8")
    req = urllib.request.Request(API.format(token, method), data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=70) as resp:
        out = json.loads(resp.read().decode("utf-8"))
    if not out.get("ok"):
        raise RuntimeError(out)
    return out["result"]


# ------------------------------------------------------------------ отсчёт
EVENTS = {
    "newyear": ("🎄", "New Year", lambda y: datetime(y + 1, 1, 1, tzinfo=TZ)),
    "christmas": ("🎄", "Christmas", lambda y: datetime(y, 12, 25, tzinfo=TZ)),
}


def target_of(event, now):
    _emoji, _name, make = EVENTS[event]
    t = make(now.year)
    if t <= now:                      # в этом году уже прошло — считаем до следующего
        t = make(now.year + 1)
    return t


def unit(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def countdown_text(event="newyear", now=None):
    now = now or datetime.now(TZ)
    emoji, name, _ = EVENTS[event]
    left = int((target_of(event, now) - now).total_seconds())
    d, rest = divmod(left, 86400)
    h, rest = divmod(rest, 3600)
    m, s = divmod(rest, 60)
    return (f"{emoji} Time until {name}:\n\n"
            f"🗓️ {unit(d, 'day')}\n"
            f"⏰ {unit(h, 'hour')}\n"
            f"⏳ {unit(m, 'minute')}\n"
            f"⏱️ {unit(s, 'second')}")


def keyboard(event):
    return {"inline_keyboard": [[{"text": "🔄 Обновить", "callback_data": event}]]}


# ------------------------------------------------------------------ бот
COMMANDS = {"/start": "newyear", "/newyear": "newyear", "/christmas": "christmas"}


def handle(token, upd):
    if "message" in upd:
        msg = upd["message"]
        text = (msg.get("text") or "").split("@")[0].split()[0] if msg.get("text") else ""
        event = COMMANDS.get(text)
        for ev in ([event] if event and text != "/start" else ["christmas", "newyear"]):
            call(token, "sendMessage", chat_id=msg["chat"]["id"],
                 text=countdown_text(ev), reply_markup=keyboard(ev))
    elif "callback_query" in upd:
        q = upd["callback_query"]
        event = q.get("data") if q.get("data") in EVENTS else "newyear"
        try:
            call(token, "editMessageText", chat_id=q["message"]["chat"]["id"],
                 message_id=q["message"]["message_id"],
                 text=countdown_text(event), reply_markup=keyboard(event))
        except Exception:
            pass                      # «message is not modified» при двойном нажатии
        call(token, "answerCallbackQuery", callback_query_id=q["id"])


def main():
    token = load_token()
    me = call(token, "getMe")
    call(token, "setMyCommands", commands=[
        {"command": "newyear", "description": "Сколько до Нового года"},
        {"command": "christmas", "description": "Сколько до Рождества"},
    ])
    print(f"Бот @{me['username']} запущен. Ctrl+C — остановить.")
    offset = 0
    while True:
        try:
            updates = call(token, "getUpdates", offset=offset, timeout=50,
                           allowed_updates=["message", "callback_query"])
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print("Нет связи с Telegram, повтор через 5 с:", exc)
            time.sleep(5)
            continue
        for upd in updates:
            offset = upd["update_id"] + 1
            try:
                handle(token, upd)
            except Exception as exc:
                print("Ошибка обработки:", exc)


if __name__ == "__main__":
    main()
