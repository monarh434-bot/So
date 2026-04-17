import os
import json
import asyncio
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# ====== ВПИШИ СЮДА СВОИ ДАННЫЕ ======
API_ID = 730880
API_HASH = "9ca11338796d375b98ab716bc20603d7"
SESSION_STRING = "1ApWapzMBu2vS2rtxe3o3dtMRcH8ugH0s-8WGEHL2EsNgKM7LJyFH7jj8KPhBAEWpEKTtS_aV8siRtsfeQEdDeYYx65yFs8v5qsfQcqzUmBp2-ag4h9K1gK6T7YTUlrqiXE-naCCrNDkFHjNnDvQ1D36GylCKBQ6_DI9UmoMxRxs9D6w7IAmHNPQwN7Gh6ZAY-KrhxkgrznRpv10712PrKoOIsSZ7FsUx_ti7YT7lUAeBxNIlLAMEsFP01FZf-Y_skijR-IFU_xHtjsCKr9yMI6k41YAlato8Mw_cZLSGaQ1ZB87XIkR-mrBZGMTe8wqz0Dnw6KYiykaJVEotnUB-5QSbf9RMYg8="
# ====================================

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "source_chat": None,
    "target_bot": None,
    "forward_mode": "file"
}


def normalize_session_string(s: str) -> str:
    if s is None:
        return ""
    s = str(s).strip()
    if "=" in s and s.lower().startswith("session string"):
        s = s.split("=", 1)[1].strip()
    # normalize common unicode dashes copied from chat/editor
    s = (
        s.replace("—", "-")
         .replace("–", "-")
         .replace("−", "-")
         .replace("\u00a0", "")
         .replace(" ", "")
         .replace("\n", "")
         .replace("\r", "")
         .replace("\t", "")
    )
    # strip surrounding quotes if user pasted them
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        s = s[1:-1].strip()
    return s


def load_config():
    if not os.path.exists(CONFIG_FILE):
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        cfg = DEFAULT_CONFIG.copy()
        cfg.update(data)
        return cfg
    except Exception:
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


config = load_config()
SESSION_STRING = normalize_session_string(SESSION_STRING)

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


@client.on(events.NewMessage(outgoing=True, pattern=r"(?i)^/helpme$"))
async def cmd_help(event):
    await event.reply(
        "Команды:\n"
        "/grouplook — сохранить текущую группу\n"
        "/grouplook -1001234567890 — сохранить группу по ID\n"
        "/botlook — сохранить текущий чат как бота/получателя\n"
        "/botlook @username_bot — сохранить бота вручную\n"
        "/mode file — отправка фото как файл\n"
        "/mode forward — пересылка фото форвардом\n"
        "/status — текущие настройки"
    )


@client.on(events.NewMessage(outgoing=True, pattern=r"(?i)^/status$"))
async def cmd_status(event):
    await event.reply(
        "Текущие настройки:\n"
        f"source_chat: {config.get('source_chat')}\n"
        f"target_bot: {config.get('target_bot')}\n"
        f"forward_mode: {config.get('forward_mode')}"
    )


@client.on(events.NewMessage(outgoing=True, pattern=r"(?i)^/mode\s+(file|forward)$"))
async def cmd_mode(event):
    mode = event.pattern_match.group(1).lower()
    config["forward_mode"] = mode
    save_config(config)
    await event.reply(f"Режим отправки сохранён: {mode}")


@client.on(events.NewMessage(outgoing=True, pattern=r"(?i)^/grouplook(?:\s+(-?\d+))?$"))
async def cmd_grouplook(event):
    manual_id = event.pattern_match.group(1)

    if manual_id:
        config["source_chat"] = int(manual_id)
        save_config(config)
        await event.reply(f"Группа сохранена вручную: {manual_id}")
        return

    config["source_chat"] = event.chat_id
    save_config(config)
    await event.reply(f"Текущая группа сохранена: {event.chat_id}")


@client.on(events.NewMessage(outgoing=True, pattern=r"(?i)^/botlook(?:\s+(.+))?$"))
async def cmd_botlook(event):
    manual_target = event.pattern_match.group(1)

    if manual_target:
        manual_target = manual_target.strip()
        config["target_bot"] = manual_target
        save_config(config)
        await event.reply(f"Бот/чат сохранён вручную: {manual_target}")
        return

    chat = await event.get_chat()
    username = getattr(chat, "username", None)

    if username:
        config["target_bot"] = f"@{username}"
    else:
        config["target_bot"] = event.chat_id

    save_config(config)
    await event.reply(f"Текущий чат сохранён как получатель: {config['target_bot']}")


@client.on(events.NewMessage)
async def forward_photo_handler(event):
    try:
        if config.get("source_chat") is None or config.get("target_bot") is None:
            return
        if event.chat_id != config["source_chat"]:
            return
        if not event.photo:
            return

        target = config["target_bot"]
        mode = config.get("forward_mode", "file")

        if mode == "forward":
            await client.forward_messages(target, event.message)
            print(f"[OK] Фото переслано форвардом: msg_id={event.message.id}")
            return

        temp_path = await event.download_media(file="/tmp/")
        if not temp_path:
            print("[WARN] Не удалось скачать фото")
            return

        try:
            await client.send_file(target, temp_path, caption="Фото из группы")
            print(f"[OK] Фото отправлено файлом: {temp_path}")
        finally:
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass

    except Exception as e:
        print(f"[ERROR] Ошибка при обработке фото: {e}")


async def main():
    print(f"[DEBUG] SESSION len={len(SESSION_STRING)}")
    print(f"[DEBUG] SESSION preview start={SESSION_STRING[:12]!r} end={SESSION_STRING[-12:]!r}")

    if not SESSION_STRING or SESSION_STRING == "YOUR_SESSION_STRING":
        raise RuntimeError("Сессия пустая. Впиши SESSION_STRING в main.py")

    try:
        await client.connect()
    except Exception as e:
        raise RuntimeError(f"Не удалось подключиться с этой сессией: {e}")

    authorized = await client.is_user_authorized()
    if not authorized:
        raise RuntimeError(
            "Сессия невалидна. Проверь, что вставил только значение SESSION_STRING без лишнего текста, "
            "и что дефисы обычные '-' а не длинные тире."
        )

    me = await client.get_me()
    print(f"[START] Авторизован как: id={me.id} username={getattr(me, 'username', None)}")
    print(f"[START] source_chat={config.get('source_chat')}")
    print(f"[START] target_bot={config.get('target_bot')}")
    print(f"[START] forward_mode={config.get('forward_mode')}")


if __name__ == "__main__":
    asyncio.run(main())
    client.run_until_disconnected()
