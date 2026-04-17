import os
import json
import asyncio
from pathlib import Path
from telethon import TelegramClient, events

API_ID = int(os.getenv('API_ID', '730880'))
API_HASH = os.getenv('API_HASH', '9ca11338796d375b98ab716bc20603d7')
SESSION_DIR = os.getenv('SESSION_DIR', '/app/data')
SESSION_NAME = os.getenv('SESSION_NAME', 'userbot')
CONFIG_PATH = os.getenv('CONFIG_PATH', f'{SESSION_DIR}/config.json')

Path(SESSION_DIR).mkdir(parents=True, exist_ok=True)
SESSION_PATH = str(Path(SESSION_DIR) / SESSION_NAME)

DEFAULT_CONFIG = {
    'source_chat': None,
    'target_bot': None,
    'forward_mode': 'file',
}


def load_config():
    path = Path(CONFIG_PATH)
    if not path.exists():
        return DEFAULT_CONFIG.copy()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        cfg = DEFAULT_CONFIG.copy()
        cfg.update(data if isinstance(data, dict) else {})
        if cfg.get('forward_mode') not in ('file', 'forward'):
            cfg['forward_mode'] = 'file'
        return cfg
    except Exception:
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    path = Path(CONFIG_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')


config = load_config()
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)


HELP_TEXT = (
    'Команды userbot:\n\n'
    '/grouplook — написать в нужной группе, чтобы сохранить её как источник фото\n'
    '/grouplook -1001234567890 — вручную задать ID группы\n\n'
    '/botlook — написать в чате с ботом, чтобы сохранить его как получателя\n'
    '/botlook @my_bot — вручную задать username/id бота\n\n'
    '/mode file — скачивать фото и отправлять файлом\n'
    '/mode forward — просто пересылать сообщение\n\n'
    '/status — показать текущие настройки\n'
    '/helpme — показать эту справку'
)


def format_status():
    return (
        'Текущие настройки:\n\n'
        f"Группа-источник: {config.get('source_chat')}\n"
        f"Получатель: {config.get('target_bot')}\n"
        f"Режим отправки: {config.get('forward_mode')}\n"
        f"Путь сессии: {SESSION_PATH}.session\n"
        f"Файл конфига: {CONFIG_PATH}"
    )


@client.on(events.NewMessage(outgoing=True, pattern=r'^/helpme$'))
async def cmd_help(event):
    await event.reply(HELP_TEXT)


@client.on(events.NewMessage(outgoing=True, pattern=r'^/status$'))
async def cmd_status(event):
    await event.reply(format_status())


@client.on(events.NewMessage(outgoing=True, pattern=r'^/mode(?:\s+(file|forward))?$'))
async def cmd_mode(event):
    mode = event.pattern_match.group(1)
    if not mode:
        await event.reply('Укажи режим: /mode file или /mode forward')
        return
    config['forward_mode'] = mode
    save_config(config)
    await event.reply(f'Режим сохранён: {mode}')


@client.on(events.NewMessage(outgoing=True, pattern=r'^/grouplook(?:\s+(.+))?$'))
async def cmd_group(event):
    arg = event.pattern_match.group(1)
    try:
        if arg:
            source_chat = int(arg.strip())
        else:
            source_chat = event.chat_id
            if source_chat is None:
                raise ValueError('Не удалось определить chat_id')
        config['source_chat'] = source_chat
        save_config(config)
        await event.reply(f'Группа-источник сохранена: {source_chat}')
    except Exception as e:
        await event.reply(f'Ошибка сохранения группы: {e}')


@client.on(events.NewMessage(outgoing=True, pattern=r'^/botlook(?:\s+(.+))?$'))
async def cmd_bot(event):
    arg = event.pattern_match.group(1)
    try:
        target = None
        if arg:
            target = arg.strip()
        else:
            chat = await event.get_chat()
            username = getattr(chat, 'username', None)
            if username:
                target = f'@{username}'
            else:
                target = event.chat_id
        config['target_bot'] = target
        save_config(config)
        await event.reply(f'Получатель сохранён: {target}')
    except Exception as e:
        await event.reply(f'Ошибка сохранения получателя: {e}')


@client.on(events.NewMessage)
async def photo_forwarder(event):
    if event.out:
        return
    source_chat = config.get('source_chat')
    target_bot = config.get('target_bot')
    if not source_chat or not target_bot:
        return
    if event.chat_id != source_chat:
        return
    if not event.photo:
        return

    try:
        mode = config.get('forward_mode', 'file')
        if mode == 'forward':
            await client.forward_messages(target_bot, event.message)
            print(f'[OK] Forwarded photo message {event.message.id} to {target_bot}')
        else:
            temp_dir = Path(SESSION_DIR) / 'temp_media'
            temp_dir.mkdir(parents=True, exist_ok=True)
            temp_path = await event.download_media(file=str(temp_dir / 'photo_'))
            await client.send_file(target_bot, temp_path, caption='Фото из подключённой группы')
            print(f'[OK] Uploaded photo {event.message.id} to {target_bot}: {temp_path}')
            try:
                Path(temp_path).unlink(missing_ok=True)
            except Exception:
                pass
    except Exception as e:
        print(f'[ERROR] Failed to send photo: {e}')


async def ensure_login():
    if not await client.is_user_authorized():
        print('Первая авторизация. Введи номер телефона, код и при необходимости 2FA пароль в логах Railway.')
        await client.start()
        print('Авторизация завершена. Сессия сохранена в volume.')


async def main():
    me = await client.get_me()
    print('Userbot запущен')
    print(f'Аккаунт: @{me.username}' if getattr(me, 'username', None) else f'Аккаунт ID: {me.id}')
    print(f'Файл сессии: {SESSION_PATH}.session')
    print(f'Конфиг: {CONFIG_PATH}')
    print(format_status())


with client:
    client.loop.run_until_complete(ensure_login())
    client.loop.run_until_complete(main())
    client.run_until_disconnected()
