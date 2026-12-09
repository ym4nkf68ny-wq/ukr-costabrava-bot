"""Publishes the next due post from queue/ to the Telegram channel.

File names in queue/: YYYY-MM-DD_HHMM_slug.txt (time = Europe/Madrid).
Optional cover image: same name with .png instead of .txt.
After publishing, files are moved to posted/.
At most MAX_PER_RUN posts are sent per run so the channel is never flooded.
"""
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
CHAT = os.environ["TELEGRAM_CHANNEL"].strip()  # e.g. @ukr_costabrava
API = f"https://api.telegram.org/bot{TOKEN}"
TZ = ZoneInfo("Europe/Madrid")
MAX_PER_RUN = 1
CAPTION_LIMIT = 1024

ROOT = Path(__file__).parent
QUEUE, POSTED = ROOT / "queue", ROOT / "posted"


def call(method, fields, files=None):
    if files:
        boundary = uuid.uuid4().hex
        body = b""
        for k, v in fields.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        for k, path in files.items():
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; "
                     f"filename=\"{path.name}\"\r\nContent-Type: image/png\r\n\r\n").encode()
            body += path.read_bytes() + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    else:
        body = json.dumps(fields).encode()
        headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(f"{API}/{method}", data=body, headers=headers)
    # Read-only calls are retried on network glitches; send calls are not,
    # so a post is never published twice.
    tries = 3 if method.startswith("get") else 1
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.load(r)
            break
        except urllib.error.HTTPError as e:
            _explain(method, e)
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == tries - 1:
                raise
            time.sleep(10)
    if not res.get("ok"):
        raise RuntimeError(res)
    return res


def _explain(method, e):
    detail = e.read().decode(errors="replace")
    if e.code == 404 and method == "getMe":
        raise SystemExit("ПОМИЛКА: неправильний токен бота. Скопіюй токен з @BotFather ще раз і онови секрет TELEGRAM_BOT_TOKEN.")
    if "member list is inaccessible" in detail or "not enough rights" in detail:
        raise SystemExit(f"ПОМИЛКА: бот не є адміном каналу {CHAT}. Додай його в адміністратори з правом «Публікувати повідомлення».")
    if "chat not found" in detail:
        raise SystemExit(f"ПОМИЛКА: канал {CHAT} не знайдено. Перевір секрет TELEGRAM_CHANNEL і що бот доданий у канал.")
    raise SystemExit(f"ПОМИЛКА Telegram ({method}): {detail}")


def due_posts(now):
    out = []
    for f in sorted(QUEUE.glob("*.txt")):
        try:
            when = datetime.strptime(f.name[:15], "%Y-%m-%d_%H%M").replace(tzinfo=TZ)
        except ValueError:
            print(f"skip (bad name): {f.name}")
            continue
        if when <= now:
            out.append(f)
    return out


def publish(txt):
    text = txt.read_text(encoding="utf-8").strip()
    img = txt.with_suffix(".png")
    if img.exists():
        if len(text) <= CAPTION_LIMIT:
            call("sendPhoto", {"chat_id": CHAT, "caption": text}, {"photo": img})
        else:
            call("sendPhoto", {"chat_id": CHAT}, {"photo": img})
            call("sendMessage", {"chat_id": CHAT, "text": text})
    else:
        call("sendMessage", {"chat_id": CHAT, "text": text})
    for f in (txt, img):
        if f.exists():
            shutil.move(str(f), POSTED / f.name)
    print(f"posted: {txt.name}")


def check_access():
    """Fails loudly if the token is wrong or the bot can't post to the channel."""
    me = call("getMe", {})["result"]
    chat = call("getChat", {"chat_id": CHAT})["result"]
    print(f"bot: @{me['username']} | chat: «{chat.get('title')}» | type: {chat.get('type')}")
    member = call("getChatMember", {"chat_id": CHAT, "user_id": me["id"]})["result"]
    can_post = member.get("status") == "creator" or member.get("can_post_messages")
    print(f"bot: @{me['username']} | channel: {chat.get('title')} | status: {member.get('status')}")
    if not can_post:
        raise SystemExit("Бот не має права публікувати в каналі: зроби його адміном з правом «Публікувати повідомлення».")


def record_stats():
    """Once a day, append the subscriber count to stats.csv."""
    f = ROOT / "stats.csv"
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    if not f.exists():
        f.write_text("date,subscribers\n", encoding="utf-8")
    if today in f.read_text(encoding="utf-8"):
        return
    n = call("getChatMemberCount", {"chat_id": CHAT})["result"]
    with f.open("a", encoding="utf-8") as out:
        out.write(f"{today},{n}\n")
    print(f"subscribers: {n}")


def main():
    check_access()
    try:
        record_stats()
    except (Exception, SystemExit) as e:  # stats must never block posting
        print(f"stats skipped: {e}")
    POSTED.mkdir(exist_ok=True)
    now = datetime.now(TZ)
    posts = due_posts(now)[:MAX_PER_RUN]
    if not posts:
        print("nothing due")
        return 0
    for p in posts:
        publish(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
