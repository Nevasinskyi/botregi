import asyncio
import html
import random
import os
import asyncio
from telethon import events
from telethon.errors import FloodWaitError
import time
import re
import psutil
from config import API_ID, API_HASH, COMMAND_PATTERNS
from dotenv import load_dotenv
from telethon.sessions import StringSession
from telethon.tl.functions.users import GetFullUserRequest
import sys
from telethon import TelegramClient, events
from pathlib import Path

#ВСЯКАЯ ХУЙНЯ ИЗ ЗА КОТОРОЙ ВСЕ РАБОТАЕТ


load_dotenv()  # подхватит .env локально; на Railway просто ничего не найдёт и пропустит

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
OWNER_ID = int(os.getenv("OWNER_ID"))

if not all([API_ID, API_HASH, OWNER_ID]):
    raise RuntimeError(
        "Не заданы API_ID, API_HASH или OWNER_ID в переменных Railway."
    )


BASE_DIR = Path(__file__).resolve().parent
PHRASES_FILE = BASE_DIR / "phrases.txt"
PHOTOS_DIR = BASE_DIR / "photos"
BASE_DIR = Path(__file__).resolve().parent


selected_template = {}

пикми_enabled = True
пикми_enabled = False


#ЕБУЧИЙ ВХОД ПО СЕССИИ

session_string = os.getenv("TELEGRAM_SESSION")

if not session_string:
    raise RuntimeError(
        "TELEGRAM_SESSION не найдена в переменных Railway"
    )

bot = TelegramClient(
    StringSession(session_string),
    API_ID,
    API_HASH
)


#ЕБАННЫЕ ПЕРЕМЕННЫЕ


# targets:
# {
#     chat_id: {
#         user_id: {
#             'username': 'username'
#         }
#     }
# }

targets = {}

# Фото:
# {
#     user_id: 'путь к фото'
# }

target_photos = {}

processing = set()


# tag_tasks:
# {
#     chat_id: asyncio.Task
# }

tag_tasks = {}

# auto_tasks:
# {
#     (chat_id, username): asyncio.Task
# }

auto_tasks = {}

# Автоответчики: (chat_id, user_id) -> текст шаблона
add_templates = {}

async def safe_send(chat_id, text, **kwargs):
    while True:
        try:
            return await bot.send_message(chat_id, text, **kwargs)
        except FloodWaitError as e:
            print(f"[FLOOD] Ждём {e.seconds} сек.")
            await asyncio.sleep(e.seconds + 1)
 
# ==============================
# СОСТОЯНИЕ ПРОЦЕССА БОТА
# ==============================

BOT_START_TIME = time.monotonic()


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.sys$'))
async def system_status_handler(event):
    if event.sender_id != OWNER_ID:
        return

    try:
        process = psutil.Process(os.getpid())
        cpu = await asyncio.to_thread(process.cpu_percent, interval=0.5)
        memory_mb = process.memory_info().rss / (1024 * 1024)

        uptime = int(time.monotonic() - BOT_START_TIME)
        days = uptime // 86400
        hours = (uptime % 86400) // 3600
        minutes = (uptime % 3600) // 60

        text = (
            "**⛧ Состояние системы ⛧**\n\n"
            f"⛧ ЦП бота: `{cpu:.1f}%`\n"
            f"⛧ ПАМЯТЬ бота: `{memory_mb:.1f} МБ`\n"
            f"⛧ система запущена: `{days}` дней "
            f"`{hours}` часов `{minutes}` минут"
        )

        await event.edit(text, parse_mode="md")

    except Exception as error:
        print(f"[SYS] Ошибка: {error}")
        await event.edit("Не удалось получить состояние бота.")


def load_templates():
    if not TEMPLATES_FILE.exists():
        return []

    return [
        line.strip()
        for line in TEMPLATES_FILE.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.restart$'))
async def restart_handler(event):
    if event.sender_id != OWNER_ID:
        return

    await event.edit("Перезапуск...")
    await bot.disconnect()
    os.execv(sys.executable, [sys.executable] + sys.argv)

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.backup$'))
async def backup_handler(event):
    if event.sender_id != OWNER_ID:
        return

    await event.edit("Собираю бэкап...")

    files_sent = 0

    if PHRASES_FILE.exists():
        await bot.send_file("me", str(PHRASES_FILE), caption="phrases.txt")
        files_sent += 1

    if PHOTOS_DIR.exists():
        for photo in PHOTOS_DIR.iterdir():
            if photo.is_file():
                await bot.send_file("me", str(photo), caption=photo.name)
                files_sent += 1

    try:
        await event.edit(f"Бэкап отправлен в Избранное. Файлов: {files_sent}")
    except Exception:
        pass

# Таблица для примерной оценки даты регистрации по ID
# (чем больше ID, тем позже зарегистрирован аккаунт)
_ID_DATE_TABLE = [
    (1000000, "2013-08-01"),
    (10000000, "2014-01-01"),
    (50000000, "2014-12-01"),
    (100000000, "2015-08-01"),
    (200000000, "2016-07-01"),
    (300000000, "2017-04-01"),
    (400000000, "2017-12-01"),
    (500000000, "2018-07-01"),
    (600000000, "2018-12-01"),
    (700000000, "2019-05-01"),
    (800000000, "2019-10-01"),
    (900000000, "2020-02-01"),
    (1000000000, "2020-08-01"),
    (1100000000, "2020-12-01"),
    (1200000000, "2021-03-01"),
    (1300000000, "2021-06-01"),
    (1400000000, "2021-09-01"),
    (1500000000, "2021-12-01"),
    (1600000000, "2022-03-01"),
    (1700000000, "2022-07-01"),
    (1800000000, "2022-11-01"),
    (1900000000, "2023-03-01"),
    (2000000000, "2023-07-01"),
    (2100000000, "2023-11-01"),
    (2200000000, "2024-03-01"),
    (2300000000, "2024-07-01"),
    (2400000000, "2024-11-01"),
    (2500000000, "2025-03-01"),
    (2600000000, "2025-07-01"),
    (2700000000, "2025-11-01"),
    (2800000000, "2026-03-01"),
]


def estimate_registration_date(user_id: int) -> str:
    for threshold, date_str in _ID_DATE_TABLE:
        if user_id <= threshold:
            return date_str
    return "после " + _ID_DATE_TABLE[-1][1]


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.info$'))
async def info_handler(event):
    if event.sender_id != OWNER_ID:
        return

    if not event.is_reply:
        await event.edit("Ответь этой командой на сообщение пользователя.")
        return

    reply = await event.get_reply_message()

    if not reply:
        await event.edit("Не удалось получить сообщение.")
        return

    user_id = reply.sender_id

    try:
        full = await bot(GetFullUserRequest(user_id))
        user = full.users[0]
        about = full.full_user.about or "—"
    except Exception as error:
        await event.edit(f"Не удалось получить данные: {error}")
        return

    username = f"@{user.username}" if user.username else "—"
    name = " ".join(filter(None, [user.first_name, user.last_name])) or "—"
    premium = "Да ✅" if getattr(user, "premium", False) else "Нет"
    verified = "Да" if getattr(user, "verified", False) else "Нет"
    is_bot = "Да" if getattr(user, "bot", False) else "Нет"
    reg_date = estimate_registration_date(user_id)

    text = (
        "⛧ ИНФОРМАЦИЯ О ПОЛЬЗОВАТЕЛЕ ⛧\n\n"
        f"Имя: {name}\n"
        f"Юзернейм: {username}\n"
        f"ID: {user_id}\n"
        f"Описание: {about}\n"
        f"Telegram Premium: {premium}\n"
        f"Верифицирован: {verified}\n"
        f"Бот: {is_bot}\n"
        f"Примерная регистрация: {reg_date}"
    )

    await event.edit(text)

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.addphrase\s+(.+)$'))
async def add_phrase_handler(event):
    global REPLY_WORDS

    if event.sender_id != OWNER_ID:
        return

    phrase = event.pattern_match.group(1).strip()

    if not phrase:
        await event.edit("Укажи текст фразы.")
        return

    with open(PHRASES_FILE, 'a', encoding='utf-8') as f:
        f.write(phrase + '\n')

    REPLY_WORDS = load_phrases()

    await event.edit(f"Фраза добавлена. Всего фраз: {len(REPLY_WORDS)}")


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.delphrase\s+(\d+)$'))
async def del_phrase_handler(event):
    global REPLY_WORDS

    if event.sender_id != OWNER_ID:
        return

    index = int(event.pattern_match.group(1)) - 1

    if index < 0 or index >= len(REPLY_WORDS):
        await event.edit(f"Нет фразы с номером {index + 1}. Всего: {len(REPLY_WORDS)}")
        return

    removed = REPLY_WORDS[index]

    # переписываем файл без удалённой строки
    remaining = REPLY_WORDS[:index] + REPLY_WORDS[index + 1:]
    with open(PHRASES_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(remaining) + ('\n' if remaining else ''))

    REPLY_WORDS = load_phrases()

    await event.edit(f"Удалена: {removed}\nОсталось фраз: {len(REPLY_WORDS)}")


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.listphrases$'))
async def list_phrases_handler(event):
    if event.sender_id != OWNER_ID:
        return

    if not REPLY_WORDS:
        await event.edit("Фраз нет.")
        return

    lines = [f"{i+1}. {p}" for i, p in enumerate(REPLY_WORDS)]
    text = "СПИСОК ФРАЗ\n\n" + "\n".join(lines)

    if len(text) > 4000:
        text = text[:4000] + "\n... (обрезано)"

    await event.edit(text)

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.addlist$'))
async def addlist_handler(event):
    if event.sender_id != OWNER_ID:
        return

    if not auto_tasks:
        await event.edit("Активных Auto-рассылок нет.")
        return

    lines = ["⛧ АКТИВНЫЕ AUTO ⛧", ""]

    for (chat_id, username), task in auto_tasks.items():
        status = "работает" if not task.done() else "завершена"
        lines.append(f"† @{username} — чат {chat_id} ({status})")

    await event.edit("\n".join(lines))

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.lockdown$'))
async def lockdown_handler(event):
    if event.sender_id != OWNER_ID:
        return

    stopped = 0

    for task in list(avto_tasks.values()):
        task.cancel()
        stopped += 1
    avto_tasks.clear()

    for task in list(auto_tasks.values()):
        task.cancel()
        stopped += 1
    auto_tasks.clear()

    for task in list(typer_tasks.values()):
        task.cancel()
        stopped += 1
    typer_tasks.clear()

    await event.edit(f"Lockdown: остановлено задач — {stopped}")



avto_tasks = {}
AVTO_MAX_MESSAGES = 20000000000000


@bot.on(events.NewMessage(
    outgoing=True,
    pattern=r'^\.avto(?:\s+(.+))?$'
))
async def avto_handler(event):
    ...
    if event.sender_id != OWNER_ID:
        return

    args = event.pattern_match.group(1)

    if args and args.strip().lower() == "stop":
        task = avto_tasks.get(event.chat_id)

        if task:
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

            await event.edit("Автоотправка остановлена.")
        else:
            await event.edit("Автоотправка не запущена.")

        return

    if not args:
        await event.edit(
            "Использование:\n"
            ".avto Привет\n"
            ".avto Привет 10\n"
            ".avto stop"
        )
        return

    if event.chat_id in avto_tasks:
        await event.edit(
            "Автоотправка уже запущена. "
            "Напиши .avto stop"
        )
        return

    parts = args.strip().rsplit(maxsplit=1)

    if len(parts) == 2 and parts[1].isdigit():
        message = parts[0]
        count = int(parts[1])
    else:
        message = args.strip()
        count = 5

    if not message:
        await event.edit("Укажи текст сообщения.")
        return

    if not 1 <= count <= AVTO_MAX_MESSAGES:
        await event.edit(
            f"Количество сообщений должно быть от 1 до "
            f"{AVTO_MAX_MESSAGES}."
        )
        return

    async def sender():
        try:
            for index in range(count):
                await bot.send_message(
                    event.chat_id,
                    message
                )

        except asyncio.CancelledError:
            raise

        except Exception as error:
            print(f"[AVTO] Ошибка: {error}")

        finally:
            if avto_tasks.get(event.chat_id) is asyncio.current_task():
                avto_tasks.pop(event.chat_id, None)

    task = asyncio.create_task(sender())
    avto_tasks[event.chat_id] = task

    await event.edit(
        f"Автоотправка запущена.\n"
        f"Количество: {count}\n"
        f"Без задержки."
    )


typer_tasks = {}  # chat_id -> task


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.typer$'))
async def typer_handler(event):
    if event.sender_id != OWNER_ID:
        return

    chat_id = event.chat_id

    task = typer_tasks.get(chat_id)
    if task and not task.done():
        await event.delete()
        return

    file_path = BASE_DIR / "typer.txt"

    if not file_path.exists():
        await event.edit("Файл typer.txt не найден")
        return

    try:
        text = file_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = file_path.read_text(encoding="cp1251")

    words = text.split()

    if not words:
        await event.edit("Файл пустой!")
        return

    await event.delete()

    async def run_typer():
        try:
            for word in words:
                await bot.send_message(chat_id, word)
                await asyncio.sleep(0.1)
            print("[TYPER] Завершено")

        except asyncio.CancelledError:
            print("[TYPER] Остановлен")
            raise

        except Exception as error:
            print(f"[TYPER] Ошибка: {error}")

        finally:
            if typer_tasks.get(chat_id) is asyncio.current_task():
                typer_tasks.pop(chat_id, None)

    typer_tasks[chat_id] = asyncio.create_task(run_typer())


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.typer stop$'))
async def typer_stop(event):
    if event.sender_id != OWNER_ID:
        return

    task = typer_tasks.get(event.chat_id)

    if task and not task.done():
        task.cancel()
        await event.delete()
    else:
        await event.delete()

async def keep_online():
    while True:
        try:
            await client(
                functions.account.UpdateStatusRequest(
                    offline=False
                )
            )
            print("[YOCIO] Статус онлайн обновлён")
        except Exception as e:
            print(f"[YOCIO] Ошибка: {e}")

        await asyncio.sleep(1)


# ==============================
# ДОПОЛНИТЕЛЬНЫЕ КОМАНДЫ УПРАВЛЕНИЯ
# ==============================

import re

# Настройки этого блока
CONTROL_PREFIX = "."
CONTROL_DELETE_LIMIT = 10
CONTROL_MAX_DELETE = 100

# Последние сообщения, отправленные самим аккаунтом
_last_own_message_id = None


def control_command(text):
    """Проверяет команду с текущим префиксом."""
    if not text:
        return None, ""

    prefix = CONTROL_PREFIX

    if not text.startswith(prefix):
        return None, ""

    parts = text[len(prefix):].strip().split(maxsplit=1)

    if not parts:
        return None, ""

    command = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    return command, args


@bot.on(events.NewMessage(outgoing=True))
async def control_commands_handler(event):
    global CONTROL_PREFIX
    global CONTROL_DELETE_LIMIT
    global _last_own_message_id

    # Только аккаунт владельца
    if event.sender_id != OWNER_ID:
        return

    text = event.raw_text or ""
    command, args = control_command(text)

    # Запоминаем обычные исходящие сообщения
    if command is None:
        _last_own_message_id = event.id
        return

    # Не обрабатываем команды в группах, если сообщение переслано
    if event.fwd_from:
        return

    # ------------------------------
    # .help
    # ------------------------------
    if command == "help":
        await event.edit(
            ".help — список команд\n"
            ".status — текущие настройки\n"
            ".del — удалить эту команду и последнее своё сообщение\n"
            ".clear 10 — удалить последние cвои сообщения\n"
            ".setlimit — изменить лимит команды .clear\n"
            ".prefix ! — изменить префикс команд\n"
            ".prefix . — вернуть точку\n"
            ".stopcontrol — выключить обработчик команд\n\n"
            "Примеры:\n"
            ".clear 5\n"
            ".setlimit 30\n"
            ".prefix !"
        )
        return

    # ------------------------------
    # .status
    # ------------------------------
    if command == "status":
        await event.edit(
            "СТАТУС УПРАВЛЕНИЯ\n\n"
            f"Префикс: {CONTROL_PREFIX}\n"
            f"Лимит удаления: {CONTROL_DELETE_LIMIT}\n"
            f"Максимальное удаление: {CONTROL_MAX_DELETE}\n"
            f"Последнее сохранённое ID: {_last_own_message_id}\n"
        )
        return

    # ------------------------------
    # .prefix ! / .prefix .
    # ------------------------------
    if command == "prefix":
        new_prefix = args.strip()

        if (
            len(new_prefix) != 1
            or new_prefix.isalnum()
            or new_prefix.isspace()
        ):
            await event.edit(
                "Укажи один не буквенно-цифровой символ.\n"
                "Пример: .prefix !"
            )
            return

        CONTROL_PREFIX = new_prefix

        await event.edit(
            f"Префикс изменён на: {CONTROL_PREFIX}\n"
            f"Теперь команда помощи: {CONTROL_PREFIX}help"
        )
        return


    # ------------------------------
    # .setlimit 20
    # ------------------------------
    if command == "setlimit":
        try:
            new_limit = int(args)
        except (TypeError, ValueError):
            await event.edit("Использование: .setlimit 20")
            return

        if not 1 <= new_limit <= CONTROL_MAX_DELETE:
            await event.edit(
                f"Лимит должен быть от 1 до {CONTROL_MAX_DELETE}."
            )
            return

        CONTROL_DELETE_LIMIT = new_limit
        await event.edit(f"Лимит удаления установлен: {new_limit}")
        return

    # ------------------------------
    # .clear 10
    # Удаляет последние свои сообщения в текущем чате
    # ------------------------------
    if command == "clear":
        try:
            amount = int(args) if args else CONTROL_DELETE_LIMIT
        except ValueError:
            await event.edit("Использование: .clear 10")
            return

        if not 1 <= amount <= CONTROL_MAX_DELETE:
            await event.edit(
                f"Укажи число от 1 до {CONTROL_MAX_DELETE}."
            )
            return

        chat = await event.get_input_chat()
        ids = []

        async for message in bot.iter_messages(chat, limit=amount + 1):
            if message.sender_id == OWNER_ID:
                ids.append(message.id)

        # Удаляем команду тоже, если она попала в выборку
        if event.id not in ids:
            ids.append(event.id)

        try:
            await bot.delete_messages(chat, ids)
        except Exception as error:
            print(f"[CONTROL] Ошибка удаления: {error}")
        return

    # ------------------------------
    # .del
    # Удаляет команду и последнее сохранённое своё сообщение
    # ------------------------------
    if command == "del":
        chat = await event.get_input_chat()
        ids = [event.id]

        if _last_own_message_id is not None:
            ids.append(_last_own_message_id)

        try:
            await bot.delete_messages(chat, list(set(ids)))
            _last_own_message_id = None
        except Exception as error:
            print(f"[CONTROL] Ошибка удаления: {error}")
            await event.edit("Не удалось удалить сообщение.")
        return

    # ------------------------------
    # .stopcontrol
    # Выключает только этот обработчик
    # ------------------------------
    if command == "stopcontrol":
        bot.remove_event_handler(control_commands_handler)
        try:
            await event.edit("Обработчик дополнительных команд выключен.")
        except Exception:
            pass
        return



#УДАЛЕНИЕ КОМАНД ЧТОБЫ НЕ ОПОЗОРИТЬСЯ


@bot.on(events.NewMessage)
async def delete_commands(event):

    if not event.raw_text:
        return

    text = event.raw_text.strip()

    for pattern in COMMAND_PATTERNS:

        if re.match(
            pattern,
            text,
            re.IGNORECASE
        ):

            try:

                await event.delete()

            except Exception as e:

                print(
                    f'Delete command error: {e}'
                )

            return


#ЗАГРУЗКА ШАБЛОНОВ


def load_phrases():

    phrases = []

    try:

        with open(
            PHRASES_FILE,
            'r',
            encoding='utf-8'
        ) as f:

            content = f.read()

        # Поддержка:
        # "фраза 1"
        # "фраза 2"

        matches = re.findall(
            r'"([^"]*)"',
            content
        )

        if matches:

            phrases = [
                phrase.strip()
                for phrase in matches
                if phrase.strip()
            ]

        else:

            # Обычный формат:
            # одна фраза = одна строка

            phrases = [
                line.strip()
                for line in content.splitlines()
                if line.strip()
            ]

        if not phrases:

            phrases = [
                'фраз не нашлось',
            ]

    except FileNotFoundError:

        print(
            f'Файл не найден: {PHRASES_FILE}'
        )

        phrases = [
            'фраз не нашлось',
        ]

    except Exception as e:

        print(
            f'Ошибка загрузки фраз: {e}'
        )

        phrases = [
            'фраз не нашлось',
        ]

    print(
        f'Загружено фраз: {len(phrases)}'
    )

    return phrases


REPLY_WORDS = load_phrases()


#ФОТО


def get_random_photo():

    valid_extensions = (
        '.jpg',
        '.jpeg',
        '.png',
        '.webp',
        '.gif'
    )

    try:

        files = os.listdir(
            PHOTOS_DIR
        )

        photos = [
            file
            for file in files
            if file.lower().endswith(
                valid_extensions
            )
        ]

        if photos:

            return os.path.join(
                PHOTOS_DIR,
                random.choice(photos)
            )

    except FileNotFoundError:

        print(
            f'Папка не найдена: {PHOTOS_DIR}'
        )

    except Exception as e:

        print(
            f'Ошибка загрузки фото: {e}'
        )

    return None


#РАМКА


FRAME_SYMBOLS = [
    '⛧',
    '†'
]


#РАНДОМ ШАБЛОН


def get_random_reply():

    if not REPLY_WORDS:

        return 'no phrases'

    reply = random.choice(
        REPLY_WORDS
    )

    symbol = random.choice(
        FRAME_SYMBOLS
    )

    return (
        f'{symbol} '
        f'{reply} '
        f'{symbol}'
    )


#АВТООТВЕТЧИК


@bot.on(events.NewMessage)
async def handler(event):
    if event.out:
        return

    chat_id = event.chat_id
    user_id = event.sender_id

    if chat_id is None or user_id is None:
        return

    key = (chat_id, user_id)

    is_add_target = key in add_templates
    is_regular_target = (
        chat_id in targets and user_id in targets[chat_id]
    )

    if not is_add_target and not is_regular_target:
        return

    if key in processing:
        return

    processing.add(key)

    try:
        await asyncio.sleep(0.2)

        reply = add_templates.get(key) or get_random_reply()
        photo = target_photos.get(user_id)

        if photo and os.path.exists(photo):
            await event.reply(reply, file=photo)
        else:
            await event.reply(reply)

    except Exception as e:
        print(f"Handler error: {e}")

    finally:
        processing.discard(key)



# .STARTRP


@bot.on(
    events.NewMessage(
        pattern=r'^\.startrp\s+(.+)$'
    )
)
async def add_target(event):

    if event.sender_id != OWNER_ID:
        return

    global targets

    chat_id = event.chat_id

    args = (
        event.pattern_match
        .group(1)
        .strip()
    )

    mentions = args.split()

    if not mentions:

        print(
            'Таргеты не указаны'
        )

        return

    if chat_id not in targets:

        targets[chat_id] = {}

    added = []
    not_found = []

    for mention in mentions:

        username = (
            mention
            .lstrip('@')
        )

        user_id = None

        # Можно указать ID напрямую

        if username.isdigit():

            user_id = int(
                username
            )

        else:

            try:

                entity = await bot.get_entity(
                    mention
                )

                user_id = entity.id

            except Exception:

                user_id = None

        if user_id:

            if user_id not in targets[chat_id]:

                targets[chat_id][user_id] = {
                    'username': mention
                }

                added.append(
                    mention
                )

            else:

                not_found.append(
                    f'{mention} (уже есть)'
                )

        else:

            not_found.append(
                mention
            )

    if added:

        print(
            f'Добавлены таргеты '
            f'в чате {chat_id}: '
            f'{", ".join(added)}'
        )

    if not_found:

        print(
            f'Не найдены/уже существуют '
            f'в чате {chat_id}: '
            f'{", ".join(not_found)}'
        )


# .UNRP


@bot.on(
    events.NewMessage(
        pattern=r'^\.unrp\s+(.+)$'
    )
)
async def remove_target(event):

    if event.sender_id != OWNER_ID:
        return

    global targets
    global processing

    chat_id = event.chat_id

    if chat_id not in targets:

        print(
            f'Нет активных таргетов '
            f'в чате {chat_id}'
        )

        return

    args = (
        event.pattern_match
        .group(1)
        .strip()
    )

    mentions = args.split()

    removed = []
    not_found = []

    for mention in mentions:

        username = (
            mention
            .lstrip('@')
        )

        user_id = None

        if username.isdigit():

            user_id = int(
                username
            )

        else:

            try:

                entity = await bot.get_entity(
                    mention
                )

                user_id = entity.id

            except Exception:

                user_id = None

        if (
            user_id
            and user_id in targets[chat_id]
        ):

            del targets[chat_id][user_id]

            removed.append(
                mention
            )

            processing.discard(
                (
                    chat_id,
                    user_id
                )
            )

        else:

            not_found.append(
                mention
            )

    # Если таргетов больше нет —
    # удаляем чат из словаря

    if not targets[chat_id]:

        del targets[chat_id]

    if removed:

        print(
            f'Удалены таргеты '
            f'в чате {chat_id}: '
            f'{", ".join(removed)}'
        )

    if not_found:

        print(
            f'Не найдены таргеты '
            f'в чате {chat_id}: '
            f'{", ".join(not_found)}'
        )


# .LIST

@bot.on(
    events.NewMessage(
        pattern=r'^\.list$'
    )
)
async def list_targets(event):

    if event.sender_id != OWNER_ID:
        return

    chat_id = event.chat_id

    if (
        chat_id not in targets
        or not targets[chat_id]
    ):
        await event.respond('⛧ ТАРГЕТОВ НЕ НАШЛОСЬ ⛧')
        return

    lines = [
        f'⛧ СПИСОК ТАРГЕТОВ ({len(targets[chat_id])}) ⛧',
        ''
    ]

    for user_id, data in targets[chat_id].items():

        username = data.get('username', str(user_id))

        if username.startswith('@'):
            display = username
        elif username.isdigit():
            display = f'ID: {username}'
        else:
            display = f'@{username}'

        lines.append(f'† {display} — {user_id}')

    message = '\n'.join(lines)

    await event.respond(message)


# .CLEAR RP


@bot.on(
    events.NewMessage(
        pattern=r'^\.clearrp$'
    )
)
async def clear_targets(event):

    if event.sender_id != OWNER_ID:
        return

    global targets

    chat_id = event.chat_id

    if chat_id in targets:

        count = len(
            targets[chat_id]
        )

        del targets[chat_id]

        print(
            f'Удалено таргетов: '
            f'{count} '
            f'в чате {chat_id}'
        )

    else:

        print(
            f'Нет активных таргетов '
            f'в чате {chat_id}'
        )


# .PHOTO


@bot.on(
    events.NewMessage(
        pattern=r'^\.photo\s+(\S+)\s+(.+)$'
    )
)
async def set_photo(event):

    if event.sender_id != OWNER_ID:
        return

    username = (
        event.pattern_match
        .group(1)
        .strip()
    )

    photo_name = (
        event.pattern_match
        .group(2)
        .strip()
    )

    try:

        entity = await bot.get_entity(
            username
        )

        user_id = entity.id

        photo_path = os.path.join(
            PHOTOS_DIR,
            photo_name
        )

        if not os.path.isfile(
            photo_path
        ):

            print(
                f'Фото не найдено: '
                f'{photo_path}'
            )

            return

        target_photos[user_id] = (
            photo_path
        )

        print(
            f'Фото установлено для '
            f'{username}: '
            f'{photo_path}'
        )

    except Exception as e:

        print(
            f'Photo error: {e}'
        )


# .ID


# .ID — ПОКАЗАТЬ ID ПОЛЬЗОВАТЕЛЯ В ЧАТЕ

@bot.on(
    events.NewMessage(
        pattern=r'^\.id$'
    )
)
async def get_id(event):

    if event.sender_id != OWNER_ID:
        return

    try:
        if event.is_reply:
            reply = await event.get_reply_message()

            if reply:
                user_id = reply.sender_id
            else:
                user_id = event.sender_id

        elif event.is_private:
            user_id = event.chat_id

        else:
            user_id = event.sender_id

        await event.respond(
            f'айди пользователя: {user_id}'
        )

    except Exception as e:
        print(f'ID error: {e}')


# .CHATID — ПОКАЗАТЬ ID ТЕКУЩЕГО ЧАТА

@bot.on(
    events.NewMessage(
        pattern=r'^\.chatid$'
    )
)
async def get_chat_id(event):

    if event.sender_id != OWNER_ID:
        return

    chat_id = event.chat_id

    await event.respond(
        f'айди чата: {chat_id}'
    )


# ПИКМИ — НАСТРОЙКИ


KAOMOJI = [
    '(灬ºωº灬)♡',
    '(≧◔◡◔≦)',
    '(´,,•ω•,,)♡',
    '(｡•̀ᴗ-)✧',
    '(๑>◡<๑)',
    '(〃ω〃)',
    '(｡･ω･｡)',
    '(≧▽≦)',
    '(♡˙︶˙♡)',
    '( ˶ˆ꒳ˆ˵ )'
]


SMALL_ELEMENTS = [
    '♡',
    '♥',
    '💓',
    '💗',
    '💞',
    '💖',
    '🥺',
    '✨',
    '🌸',
    '🎀'
]


WORDS = [
    'ня~',
    'ню~',
    'мяу~',
    'сенпай~'
]


ACTIONS = [
    '*молчит*',
    '*смущается*',
    '*отводит взгляд*',
    '*тихо смотрит*',
    '*прячется*',
    '*тихо улыбается*'
]


# ЗАИКАНИЕ


def stutter_word(word):

    if len(word) < 4:
        return word

    if word.startswith(
        (
            '@',
            '#',
            'http',
            'www.',
            'https://',
            'tg://'
        )
    ):

        return word

    match = re.match(
        r'^([А-Яа-яA-Za-zЁё]+)(.*)$',
        word
    )

    if not match:
        return word

    letters = match.group(1)
    ending = match.group(2)

    if random.random() < 0.55:

        first = letters[0]

        return (
            f'{first}-{letters}'
            f'{ending}'
        )

    count = random.choice(
        [2, 3]
    )

    if len(letters) <= count:
        return word

    prefix = letters[:count]

    return (
        f'{prefix}-{letters}'
        f'{ending}'
    )


def stutter_text(text):

    words = text.split()

    candidates = []

    for index, word in enumerate(words):

        clean = word.strip(
            '.,!?;:"\'()[]{}'
        )

        if len(clean) < 4:
            continue

        if clean.startswith(
            (
                '@',
                '#',
                'http',
                'www.'
            )
        ):

            continue

        candidates.append(
            index
        )

    if not candidates:
        return text

    count = 1

    if len(candidates) >= 3:

        if random.random() < 0.20:

            count = 2

    selected = random.sample(
        candidates,
        min(
            count,
            len(candidates)
        )
    )

    for index in selected:

        words[index] = stutter_word(
            words[index]
        )

    return ' '.join(words)


# МАЙКЕ ПИКМИ


def make_пикми(text):

    if not text:
        return text

    result = text

    result = stutter_text(
        result
    )

    result += ' ' + random.choice(
        KAOMOJI
    )

    result += ' ' + random.choice(
        SMALL_ELEMENTS
    )

    result += ' ' + random.choice(
        WORDS
    )

    result += ' ' + random.choice(
        ACTIONS
    )

    result += ' 👉👈'

    if len(result) > len(text) + 200:

        return text

    return result


# .PICKMEON


@bot.on(
    events.NewMessage(
        pattern=r'^\.pickmeon$'
    )
)
async def пикми_on(event):

    global пикми_enabled

    if event.sender_id != OWNER_ID:
        return

    пикми_enabled = True

    print(
        'пикми режим включён.'
    )


# .PICKMEOFF


@bot.on(
    events.NewMessage(
        pattern=r'^\.pickmeoff$'
    )
)
async def pickme_off(event):

    global пикми_enabled

    if event.sender_id != OWNER_ID:
        return

    пикми_enabled = False

    print(
        'пикми режим выключен.'
    )


# пикми


@bot.on(events.NewMessage)
async def пикми_editor(event):

    global пикми_enabled

    if not event.out:
        return

    if event.sender_id != OWNER_ID:
        return

    if not пикми_enabled:
        return

    text = event.raw_text.strip()

    if not text:
        return

    # Команды не редактируем

    if (
        text.startswith('.')
        or text.startswith('!')
    ):

        return

    # Ссылки не редактируем

    if (
        text.startswith('http://')
        or text.startswith('https://')
        or text.startswith('www.')
    ):

        return

    try:

        new_text = make_пикми(
            text
        )

        if not new_text:
            return

        if new_text == text:
            return

        await event.edit(
            new_text
        )

    except Exception as e:

        print(
            f'пикми editor error: {e}'
        )

# ==========================================
# .ADD ТЕКСТ @USERNAME
# ==========================================

@bot.on(
    events.NewMessage(
        pattern=r'^\.add\s+(.+)\s+@([A-Za-z0-9_]{5,32})$'
    )
)
async def start_auto_message(event):

    if event.sender_id != OWNER_ID:
        return

    text = (
        event.pattern_match
        .group(1)
        .strip()
    )

    username = (
        event.pattern_match
        .group(2)
        .strip()
        .lower()
    )

    chat_id = event.chat_id

    key = (
        chat_id,
        username
    )

    try:

        entity = await bot.get_entity(
            username
        )

        user_id = entity.id

        # Если уже есть Auto —
        # сначала останавливаем его

        old_task = auto_tasks.get(
            key
        )

        if old_task:

            old_task.cancel()

            try:
                await old_task
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

            auto_tasks.pop(
                key,
                None
            )

        # Создаём новую задачу

        task = asyncio.create_task(
            auto_message_task(
                chat_id,
                user_id,
                username,
                text
            )
        )

        auto_tasks[key] = task

        print(
            f'Auto запущен: '
            f'@{username}, '
            f'chat={chat_id}'
        )

    except Exception as e:

        print(
            f'Ошибка запуска Auto: {e}'
        )

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.broadcast\s+(.+)$'))
async def broadcast_handler(event):
    if event.sender_id != OWNER_ID:
        return

    text = event.pattern_match.group(1).strip()

    if text.lower() == "confirm" or text.lower().startswith("confirm "):
        return  # обрабатывается ниже отдельным хендлером

    await event.edit(
        f"Разослать это сообщение во ВСЕ чаты?\n\n"
        f"«{text}»\n\n"
        f"Это может занять время и привлечь внимание Telegram к аккаунту.\n"
        f"Чтобы подтвердить, напиши:\n"
        f".broadcast confirm {text}"
    )


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.broadcast confirm\s+(.+)$'))
async def broadcast_confirm_handler(event):
    if event.sender_id != OWNER_ID:
        return

    text = event.pattern_match.group(1).strip()

    await event.edit("Рассылка начата...")

    sent = 0
    skipped = 0

    async for dialog in bot.iter_dialogs():
        if dialog.is_user and not dialog.entity.bot:
            try:
                await safe_send(dialog.id, text)
                sent += 1
                await asyncio.sleep(1.5)  # пауза между чатами, снижает риск флуд-бана
            except Exception as error:
                print(f"[BROADCAST] Ошибка в чате {dialog.id}: {error}")
                skipped += 1

    try:
        await bot.send_message("me", f"Рассылка завершена. Отправлено: {sent}, пропущено: {skipped}")
    except Exception:
        pass

@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.addphoto\s+@?([A-Za-z0-9_]{3,32})$'))
async def add_photo_handler(event):
    if event.sender_id != OWNER_ID:
        return

    username = event.pattern_match.group(1).strip()

    if not event.is_reply:
        await event.edit("Ответь этой командой на сообщение с фото.")
        return

    reply = await event.get_reply_message()

    if not reply or not reply.photo:
        await event.edit("В том сообщении нет фото.")
        return

    try:
        entity = await bot.get_entity(username)
        user_id = entity.id
    except Exception:
        await event.edit(f"Не удалось найти пользователя @{username}.")
        return

    PHOTOS_DIR.mkdir(exist_ok=True)
    file_name = f"{username}_{user_id}.jpg"
    file_path = PHOTOS_DIR / file_name

    await bot.download_media(reply, file=str(file_path))

    target_photos[user_id] = str(file_path)

    await event.edit(f"Фото сохранено и назначено для @{username}.")


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.delphoto\s+@?([A-Za-z0-9_]{3,32})$'))
async def del_photo_handler(event):
    if event.sender_id != OWNER_ID:
        return

    username = event.pattern_match.group(1).strip()

    try:
        entity = await bot.get_entity(username)
        user_id = entity.id
    except Exception:
        await event.edit(f"Не удалось найти пользователя @{username}.")
        return

    photo_path = target_photos.pop(user_id, None)

    if photo_path:
        try:
            os.remove(photo_path)
        except Exception:
            pass
        await event.edit(f"Фото для @{username} удалено.")
    else:
        await event.edit(f"У @{username} не было назначенного фото.")


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.listphotos$'))
async def list_photos_handler(event):
    if event.sender_id != OWNER_ID:
        return

    if not target_photos:
        await event.edit("Фото никому не назначены.")
        return

    lines = ["⛧ НАЗНАЧЕННЫЕ ФОТО ⛧", ""]

    for user_id, path in target_photos.items():
        lines.append(f"† ID {user_id} — {os.path.basename(path)}")

    await event.edit("\n".join(lines))

# ==========================================
# .STOPADD @USERNAME
# ==========================================

@bot.on(
    events.NewMessage(
        pattern=r'^\.stopadd\s+@?([A-Za-z0-9_]{5,32})$'
    )
)
async def stop_auto_message(event):

    if event.sender_id != OWNER_ID:
        return

    username = (
        event.pattern_match
        .group(1)
        .strip()
        .lower()
    )

    chat_id = event.chat_id

    key = (
        chat_id,
        username
    )

    print(
        f'Остановка Auto: '
        f'@{username}, '
        f'chat={chat_id}'
    )

    task = auto_tasks.pop(
        key,
        None
    )

    if task:

        task.cancel()

        print(
            f'Auto успешно остановлен: '
            f'@{username}'
        )

    else:

        print(
            f'Auto не найден: '
            f'@{username} '
            f'в чате {chat_id}'
        )
 
# ==============================
# ВЕЧНЫЙ "ПЕЧАТАЕТ..." В ЧАТЕ
# ==============================

typing_tasks = {}  # chat_id -> task


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.prints$'))
async def typing_handler(event):
    if event.sender_id != OWNER_ID:
        return

    chat_id = event.chat_id

    task = typing_tasks.get(chat_id)
    if task and not task.done():
        await event.edit("Уже включено в этом чате. Остановить: .prints stop")
        return

    await event.delete()

    async def keep_typing():
        try:
            while True:
                async with bot.action(chat_id, 'typing'):
                    await asyncio.sleep(4)
        except asyncio.CancelledError:
            print(f"[TYPING] Остановлен в чате {chat_id}")
            raise
        except Exception as error:
            print(f"[TYPING] Ошибка: {error}")
        finally:
            if typing_tasks.get(chat_id) is asyncio.current_task():
                typing_tasks.pop(chat_id, None)

    typing_tasks[chat_id] = asyncio.create_task(keep_typing())


@bot.on(events.NewMessage(outgoing=True, pattern=r'^\.prints stop$'))
async def typing_stop_handler(event):
    if event.sender_id != OWNER_ID:
        return

    task = typing_tasks.get(event.chat_id)

    if task and not task.done():
        task.cancel()
        try:
            await event.edit("Статус «печатает» остановлен.")
        except Exception:
            pass
    else:
        try:
            await event.edit("Не было запущено.")
        except Exception:
            pass

# ==========================================
# АВТОСООБЩЕНИЕ
# ==========================================

auto_tasks = {}


async def auto_message_task(
    chat_id,
    user_id,
    username,
    text
):
    try:

        while True:

            await asyncio.sleep(100 / 1000)

            message = (
                f'<a href="tg://user?id={user_id}">'
                f'{html.escape(text)}'
                f'</a>'
            )

            await bot.send_message(
                chat_id,
                message,
                parse_mode='html'
            )

            print(
                f'Автосообщение отправлено '
                f'@{username} в чат {chat_id}'
            )

    except asyncio.CancelledError:

        print(
            f'Auto остановлен: '
            f'@{username}'
        )

    except Exception as e:

        print(
            f'Auto error: {e}'
        )

# .MENU


@bot.on(
    events.NewMessage(
        pattern=r'^\.menu$'
    )
)
async def show_menu(event):

    if event.sender_id != OWNER_ID:
        return

    menu_text = (
    "▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
    "⛧ yocio menu ⛧\n"
    "▬▬▬▬▬▬▬▬▬▬▬▬▬\n\n"
        "Таргеты и автоответчик\n"
        "⛧ .startrp @user1 @user2 — добавить таргетов\n"
        "⛧ .unrp @user1 @user2 — удалить таргетов\n"
        "⛧ .list — список таргетов\n"
        "⛧ .clearrp — удалить всех таргетов\n\n"

        "Фото для таргетов\n"
        "⛧ .photo @username photo.jpg — назначить фото из файла\n"
        "⛧ .addphoto @username — назначить фото реплаем на картинку\n"
        "⛧ .delphoto @username — удалить фото у таргета\n"
        "⛧ .listphotos — список назначенных фото\n\n"

        "Авто/add\n"
        "⛧ .avto текст — автоотправка в этот чат\n"
        "⛧ .avto текст 10 — автоотправка с лимитом сообщений\n"
        "⛧ .avto stop — остановить автоотправку\n"
        "⛧ .add текст @user — запустить add\n"
        "⛧ .stopadd @user — остановить add\n"
        "⛧ .addlist — список активных .add\n"
        "⛧ .broadcast текст — разослать во все личные чаты\n\n"

        "Тайпер\n"
        "⛧ .typer — запустить тайпер из файла\n"
        "⛧ .typer stop — остановить тайпер\n\n"

        "Фразы автоответчика\n"
        "⛧ .addphrase текст — добавить фразу\n"
        "⛧ .delphrase номер — удалить фразу\n"
        "⛧ .listphrases — список фраз с номерами\n\n"

        "Пикми режим\n"
        "⛧ .pickmeon — включить\n"
        "⛧ .pickmeoff — выключить\n\n"

        "Управление сообщениями\n"
        "⛧ .del — удалить команду и последнее своё сообщение\n"
        "⛧ .clear 10 — удалить последние свои сообщения\n"
        "⛧ .setlimit 20 — изменить лимит .clear\n"
        "⛧ .prefix ! — изменить префикс команд\n"
        "⛧ .stopcontrol — выключить обработчик доп. команд\n"
        "⛧ .status — текущие настройки управления\n"
        "⛧ .help — список команд управления\n\n"

        "Система \n"
        "⛧ .sys — загрузка CPU, память, аптайм\n"
        "⛧ .restart — перезапустить юзербота\n"
        "⛧ .backup — бэкап файлов в Избранное\n"
        "⛧ .lockdown — аварийно остановить все процессы\n"
        "⛧ .id — показать айди пользователя\n"
        "⛧ .chatid — показать айди чата\n"
        "⛧ .menu — меню\n\n"

        "Дополнительное\n"
        "⛧ .info — данные о пользователе (реплаем на сообщение)\n"
        "⛧ .prints — вечный статус \"печатает\" в чате\n"
        "⛧ .prints stop — остановить\n"
        "⛧             КРЕЙЗИ БОХ     ⛧\n\n"

        "⛧ <a href=\"https://t.me/sertypa\">owner</a> ⛧"
    )

    await event.respond(menu_text, parse_mode='html', link_preview=False)


# ЗАПУСК

async def main():
    print("Запускается...")

    await bot.connect()

    if not await bot.is_user_authorized():
        raise RuntimeError(
            "Сессия не авторизована. "
            "Проверь значение TELEGRAM_SESSION в Railway."
        )

    print("Успешный запуск")

    # Запуск фоновой задачи
    asyncio.create_task(keep_online())

    await bot.run_until_disconnected()


# START

if __name__ == '__main__':

    try:
        asyncio.run(
            main()
        )

    except KeyboardInterrupt:
        print('\nUserbot stopped')
