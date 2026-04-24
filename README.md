# Quake Timing Bot

Telegram-бот для тренировки таймингов в Quake Live.

## Деплой на Render

### 1. GitHub

1. Создай репозиторий на github.com (например `quake-timing-bot`)
2. Загрузи файлы: `bot.py`, `requirements.txt`, `Procfile`

### 2. Render

1. Зайди на render.com → Sign up (можно через GitHub)
2. New → **Background Worker**
3. Подключи свой GitHub репозиторий
4. Настройки:
   - **Name**: quake-timing-bot
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
5. Environment Variables → Add:
   - **Key**: `BOT_TOKEN`
   - **Value**: вставь свой токен от BotFather
6. Create Background Worker

Бот запустится через 1-2 минуты.

## Команды бота

- `/start` — главное меню, выбор режима
- Режимы: +25 (RA/YA), +35 (Mega Health), MIX

## Как работает

1. Бот показывает время подбора предмета
2. Ты вводишь время респавна (например `07`)
3. 60 карточек подряд
4. В конце — результат + список ошибок
