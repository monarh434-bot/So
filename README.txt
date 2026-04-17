Userbot Telethon для Railway Volume

Что делает:
- Ловит фото из одной выбранной группы
- Отправляет фото в выбранного бота
- Сессия Telegram хранится в Railway Volume
- Настройки group/bot/mode хранятся там же в config.json

Файлы:
- main.py — вся логика в одном .py
- requirements.txt
- Procfile
- .env.example

Как запустить на Railway:
1. Залей эти файлы в GitHub
2. Подключи репозиторий в Railway
3. Создай Volume и укажи mount path: /app/data
4. В Variables добавь:
   API_ID
   API_HASH
   SESSION_DIR=/app/data
   SESSION_NAME=userbot
   CONFIG_PATH=/app/data/config.json
5. Первый запуск:
   - сервис попросит логин в аккаунт
   - если интерактивный ввод в Railway неудобен, лучше локально создать session-файл и загрузить его в volume
6. После успешного логина сессия сохранится в /app/data/userbot.session
7. Дальше аккаунт будет запоминаться между рестартами и деплоями

Команды userbot:
- /grouplook
- /grouplook -1001234567890
- /botlook
- /botlook @username_bot
- /mode file
- /mode forward
- /status
- /helpme

Как использовать:
1. Напиши /grouplook в нужной группе
2. Напиши /botlook в чате с нужным ботом
3. Проверь /status
4. Когда в группе появится фото — userbot его отправит в бота

Важно:
- Команды нужно писать с того же аккаунта, на котором работает userbot
- Аккаунт должен состоять в группе и иметь доступ к чату с ботом
- Для надежности лучше использовать режим /mode file
