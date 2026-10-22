
import asyncio
import re
import time
from datetime import datetime, timedelta

from vkbottle.bot import Bot, Message, rules
from vkbottle import Keyboard, Callback, KeyboardButtonColor, Text, GroupEventType, GroupTypes, User
import json

from .database import MySQLDatabase
from .settings import load_app_settings

settings = load_app_settings()
bot = Bot(token=settings.bot_token)
BOT_STARTED_AT = time.monotonic()

DEFAULT_WELCOME = (
    "%n, добро пожаловать в беседу!\n"
    "Не забудь прочитать закреплённое сообщение!\n"
    "Посмотреть ссылки на официальные ресурсы проекта: «/info»"
)
CHAT_TYPES = {
    "helper": {"title": "помощников сервера", "antiflood": 1, "silence": 0, "invite_kick": 1, "silence_role": 1},
    "adm": {"title": "администраторов", "antiflood": 1, "silence": 1, "invite_kick": 1, "silence_role": 3},
    "leader": {"title": "лидеров организаций и их заместителей", "antiflood": 1, "silence": 0, "invite_kick": 1, "silence_role": 1},
    "game": {"title": "игроков", "antiflood": 1, "silence": 0, "invite_kick": 0, "silence_role": 1},
}
ROLE_NAMES = {
    0: "Пользователь",
    1: "Модератор",
    2: "Следящий администратор",
    3: "Заместитель куратора",
    4: "Куратор",
    5: "Зам. главного администратора",
    6: "Главный администратор",
}
ALT_COMMANDS = {
    0: [],
    1: [
        "\nКоманды модераторов:",
        "/setnick — snick, nick, addnick, ник, сетник, аддник",
        "/removenick — rnick, clearnick, cnick, удалитьник, снятьник",
        "/getnick — gnick, гник, гетник",
        "/getacc — acc, гетакк, аккаунт, account",
        "/nlist — ники, всеники, nickslist, nicklist, nicks",
        "/nonick — nonicks, nonicklist, nolist, nnlist, безников",
        "/kick — кик, исключить",
        "/warn — пред, варн, pred, предупреждение",
        "/unwarn — унварн, анварн, снятьпред, минуспред",
        "/getwarn — gwarn, getwarns, гетварн, гварн",
        "/warnhistory — historywarns, whistory, историяварнов, историяпредов",
        "/warnlist — warns, wlist, варны, варнлист",
        "/staff — стафф",
        "/mute — мут, мьют, муте, addmute",
        "/unmute — снятьмут, анмут, анмьют, унмут",
        "/getmute — gmute, гмут, гетмут, чекмут",
        "/mutelist — mutes, муты, мутлист",
        "/clear — чистка, очистить, очистка",
        "/getban — чекбан, гетбан, checkban",
        "/delete — удалить",
        "/alt — альт, альтернативные",
    ],
    2: [
        "\nКоманды следящего администратора:",
        "/ban — бан, блокировка", "/unban — унбан, снятьбан",
        "/addmoder — moder", "/removerole — rrole, снятьроль",
        "/zov — зов, вызов", "/online — ozov, озов",
        "/onlinelist — olist, олист", "/banlist — bans, банлист, баны",
        "/inactivelist — inactive, ilist",
    ],
    3: [
        "\nКоманды заместителя куратора:",
        "/masskick — mkick, мкик", "/addspecadm — specadm",
        "/quiet — silence, тишина", "/welcometext — welcome, wtext",
    ],
    4: [
        "\nКоманды куратора:",
        "/rnickall — allrnick, arnick, mrnick", "/ssetnick — ssnick, ссетник",
        "/sremovenick — srnick", "/szov — serverzov, сзов",
        "/skick — скик, снят", "/addzamkur — zamkur",
    ],
    5: [
        "\nКоманды заместителя главного администратора:",
        "/addkur — kur", "/pullinfo — pulli", "/banwords — bws, банворды",
        "/filter", "/sremoverole — srrole", "/srole — prole, pullrole",
        "/sunban — сунбан, санбан", "/sban — сбан",
    ],
    6: [
        "\nКоманды главного администратора:",
        "/antiflood — af", "/invite", "/leave",
        "/addzamadmin — zamadmin, addzamadm, zadm",
        "/server — setpull, pull, сервер", "/type — тип (adm, leader, helper, game)",
        "/sync — s, синхронизация", "/editowner — owner, setowner",
        "Только менеджер: /addgladmin — gladmin, addga, га; /news",
    ],
}
HELP_COMMANDS = {
    0: [
        "Команды пользователя:",
        "/info — информация о сервере",
        "/getid — ссылка и ID пользователя",
        "/stats — статистика пользователя",
    ],
    1: [
        "\nКоманды модератора:",
        "/setnick — установить ник", "/removenick — удалить ник",
        "/getnick — посмотреть ник", "/getacc — найти пользователя по нику",
        "/nlist — пользователи с никами", "/nonick — пользователи без ников",
        "/kick — исключить пользователя", "/warn — выдать предупреждение",
        "/unwarn — снять предупреждение", "/getwarn — активные предупреждения",
        "/warnhistory — история предупреждений", "/warnlist — список предупреждений",
        "/staff — состав администрации", "/mute — выдать мут",
        "/unmute — снять мут", "/getmute — информация о муте",
        "/mutelist — список мутов", "/clear — очистить сообщения",
        "/getban — информация о блокировках", "/delete — удалить сообщение",
        "/alt — альтернативные названия команд",
    ],
    2: [
        "\nКоманды следящего администратора:",
        "/ban — заблокировать пользователя", "/unban — снять блокировку",
        "/addmoder — назначить модератора", "/removerole — снять роль",
        "/zov — вызвать участников", "/online — вызвать пользователей онлайн",
        "/onlinelist — список пользователей онлайн", "/banlist — список блокировок",
        "/inactivelist — неактивные пользователи",
    ],
    3: [
        "\nКоманды заместителя куратора:",
        "/masskick — массовое исключение", "/addspecadm — назначить следящего администратора",
        "/quiet — режим тишины", "/welcometext — изменить приветствие",
    ],
    4: [
        "\nКоманды куратора:",
        "/rnickall — удалить все ники", "/ssetnick — установить ник на сервере",
        "/sremovenick — удалить ник на сервере", "/szov — вызов по серверу",
        "/skick — исключить с сервера", "/addzamkur — назначить заместителя куратора",
    ],
    5: [
        "\nКоманды заместителя главного администратора:",
        "/addkur — назначить куратора", "/pullinfo — информация о сервере",
        "/banwords — запрещённые слова", "/filter — фильтр запрещённых слов",
        "/sremoverole — снять роль на сервере", "/srole — выдать роль на сервере",
        "/sunban — снять серверную блокировку", "/sban — серверная блокировка",
    ],
    6: [
        "\nКоманды главного администратора:",
        "/antiflood — управление антифлудом", "/invite — приглашения модераторами",
        "/leave — исключение при выходе", "/addzamadmin — назначить заместителя ГА",
        "/server — привязать беседу", "/type — выбрать тип беседы",
        "/sync — синхронизировать беседы", "/editowner — изменить служебного владельца",
    ],
}
PROFILE_CACHE_TTL = 21600
_vk_name_cache: dict[int, tuple[str, float]] = {}
_chat_access_cache: dict[int, float] = {}
_role_cache: dict[tuple[int, int], tuple[int, float]] = {}
_chat_settings_cache: dict[int, tuple[dict, float]] = {}
_mute_cache: dict[tuple[int, int], tuple[dict | bool, float]] = {}
_known_chat_cache: dict[int, tuple[bool, float]] = {}

async def get_logic(number = int):
    if number < 1: return False
    else: return True

async def getID(arg=str):
    value = str(arg or "").strip().strip("[]<>")
    mention = re.search(r"(?:^|\[)id(\d+)(?:\||$)", value, re.IGNORECASE)
    if mention:
        return int(mention.group(1))
    direct = re.fullmatch(r"(?:id)?(\d+)", value, re.IGNORECASE)
    if direct:
        return int(direct.group(1))
    screen_name = re.sub(r"^https?://", "", value, flags=re.IGNORECASE)
    screen_name = re.sub(r"^(?:www\.)?(?:vk\.com|vk\.ru)/", "", screen_name, flags=re.IGNORECASE)
    screen_name = screen_name.split("?", 1)[0].strip("/")
    if not screen_name or "/" in screen_name:
        return False
    try:
        resolved = await bot.api.utils.resolve_screen_name(screen_name)
        object_id = getattr(resolved, "object_id", None)
        object_type = str(getattr(resolved, "type", "user")).lower()
        if object_id and "user" in object_type:
            return int(object_id)
    except Exception:
        return False
    return False

async def get_string(text=[], arg=int):
    data_string = []
    for i in range(len(text)):
        if i < arg: pass
        else: data_string.append(text[i])
    return_string = " ".join(data_string)
    if return_string == "": return False
    else: return return_string

database = MySQLDatabase(settings.mysql)
sql = database.cursor()
async def check_chat(chat_id=int):
    chat_id = int(chat_id)
    cached = _known_chat_cache.get(chat_id)
    if cached and time.time() - cached[1] < 60:
        return cached[0]
    await sql.execute("SELECT 1 FROM chats WHERE chat_id = ? LIMIT 1", (chat_id,))
    exists = await sql.fetchone() is not None
    _known_chat_cache[chat_id] = (exists, time.time())
    return exists

async def ensure_chat_tables(chat_id: int):
    """Create all per-chat tables. Safe to call repeatedly during /sync."""
    if not isinstance(chat_id, int) or chat_id < 1:
        raise ValueError("Invalid chat_id")
    await sql.execute(
        f"CREATE TABLE IF NOT EXISTS permissions_{chat_id} (user_id BIGINT, level BIGINT);"
    )
    await sql.execute(f"CREATE TABLE IF NOT EXISTS nicks_{chat_id} (user_id BIGINT, nick TEXT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS banwords_{chat_id} (banword TEXT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS warns_{chat_id} (user_id BIGINT, count BIGINT, moder BIGINT, reason TEXT, date DOUBLE, date_string TEXT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS mutes_{chat_id} (user_id BIGINT, moder TEXT, reason TEXT, date DOUBLE, date_string TEXT, time BIGINT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS bans_{chat_id} (user_id BIGINT, moder BIGINT, reason TEXT, date DOUBLE, date_string TEXT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS messages_{chat_id} (user_id BIGINT, date DOUBLE, date_string TEXT, message_id BIGINT, cmid BIGINT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS warnhistory_{chat_id} (user_id BIGINT, count BIGINT, moder BIGINT, reason TEXT, date DOUBLE, date_string TEXT);")
    await sql.execute(f"CREATE TABLE IF NOT EXISTS punishments_{chat_id} (user_id BIGINT, date TEXT);")

async def new_chat(chat_id=int, peer_id=int, owner_id=int):
    await sql.execute(
        "INSERT INTO chats (chat_id, peer_id, owner_id, welcome_text, in_pull, "
        "invite_kick, leave_kick, `filter`, antiflood, silence, is_synced, chat_type, chat_title) "
        "VALUES (?, ?, ?, ?, 0, 1, 0, 0, 1, 0, 0, 'helper', 'Беседа')",
        (chat_id, peer_id, owner_id, DEFAULT_WELCOME),
    )
    await ensure_chat_tables(chat_id)
    await database.commit()
    _known_chat_cache[int(chat_id)] = (True, time.time())

async def get_role(user_id = int, chat_id = int):
    cache_key = (int(user_id), int(chat_id))
    cached = _role_cache.get(cache_key)
    if cached and time.time() - cached[1] < 15:
        return cached[0]
    await sql.execute(
        "SELECT "
        "(SELECT MAX(level) FROM global_managers WHERE user_id = ?), "
        "(SELECT MAX(level) FROM permissions WHERE chat_id = ? AND user_id = ?)",
        (user_id, chat_id, user_id),
    )
    manager_level, local_level = await sql.fetchone() or (None, None)
    if manager_level == 2:
        level = 6
    else:
        level = int(local_level or 0)
    _role_cache[cache_key] = (level, time.time())
    return level

async def is_global_manager(user_id: int) -> bool:
    await sql.execute(
        "SELECT 1 FROM global_managers WHERE user_id = ? AND level = 2 LIMIT 1",
        (user_id,),
    )
    return await sql.fetchone() is not None

async def is_chat_owner(user_id: int, chat_id: int) -> bool:
    await sql.execute(
        "SELECT 1 FROM chats WHERE chat_id = ? AND owner_id = ? LIMIT 1",
        (chat_id, user_id),
    )
    return await sql.fetchone() is not None

async def can_manage_chat_setup(user_id: int, chat_id: int) -> bool:
    return (
        await is_global_manager(user_id)
        or await is_chat_owner(user_id, chat_id)
        or await get_role(user_id, chat_id) >= 6
    )

async def get_chat_activation_state(chat_id: int) -> tuple[int, bool]:
    await sql.execute(
        "SELECT in_pull, is_synced FROM chats WHERE chat_id = ?", (chat_id,)
    )
    row = await sql.fetchone()
    return (int(row[0] or 0), bool(row[1])) if row else (0, False)

async def is_chat_ready(chat_id: int) -> bool:
    server_id, is_synced = await get_chat_activation_state(chat_id)
    return server_id > 0 and is_synced

async def mark_chat_synced(chat_id: int, value: bool) -> None:
    await sql.execute(
        "UPDATE chats SET is_synced = ? WHERE chat_id = ?", (int(value), chat_id)
    )

def chat_type_keyboard(chat_id: int) -> Keyboard:
    keyboard = Keyboard(inline=True)
    for index, chat_type in enumerate(("adm", "leader", "helper", "game")):
        if index == 2:
            keyboard.row()
        keyboard.add(
            Callback(
                chat_type,
                {"command": "setup_type", "type": chat_type, "chatId": chat_id},
            ),
            color=KeyboardButtonColor.PRIMARY,
        )
    return keyboard

def start_chat_keyboard() -> Keyboard:
    return Keyboard(inline=True).add(
        Text('/start'), color=KeyboardButtonColor.POSITIVE
    )

def sync_chat_keyboard(chat_id: int) -> Keyboard:
    return Keyboard(inline=True).add(
        Callback(
            "Синхронизировать",
            {"command": "setup_sync", "chatId": chat_id},
        ),
        color=KeyboardButtonColor.POSITIVE,
    )

async def get_warns(user_id=int, chat_id=int):
    await sql.execute(f"SELECT count FROM warns_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch == None: return 0
    else: return fetch[0]

async def cache_vk_profiles(profiles) -> None:
    rows = []
    updated_at = time.time()
    for profile in profiles:
        if isinstance(profile, dict):
            profile_id = profile.get("id")
            first_name = profile.get("first_name", "")
            last_name = profile.get("last_name", "")
        else:
            profile_id = getattr(profile, "id", None)
            first_name = getattr(profile, "first_name", "")
            last_name = getattr(profile, "last_name", "")
        if not profile_id or profile_id < 1 or not (first_name or last_name):
            continue
        full_name = f"{first_name} {last_name}".strip()
        _vk_name_cache[int(profile_id)] = (full_name, updated_at)
        rows.append((int(profile_id), str(first_name), str(last_name), updated_at))
    if not rows:
        return
    placeholders = ", ".join("(?, ?, ?, ?)" for _ in rows)
    parameters = tuple(value for row in rows for value in row)
    await sql.execute(
        "INSERT INTO user_profiles (user_id, first_name, last_name, updated_at) "
        f"VALUES {placeholders} ON DUPLICATE KEY UPDATE "
        "first_name = VALUES(first_name), last_name = VALUES(last_name), "
        "updated_at = VALUES(updated_at)",
        parameters,
    )

async def get_vk_names(user_ids) -> dict[int, str]:
    ids = list(dict.fromkeys(int(item) for item in user_ids if int(item) > 0))
    result: dict[int, str] = {}
    now = time.time()
    unresolved = []
    for user_id in ids:
        cached = _vk_name_cache.get(user_id)
        if cached and now - cached[1] < PROFILE_CACHE_TTL:
            result[user_id] = cached[0]
        else:
            unresolved.append(user_id)

    if unresolved:
        placeholders = ", ".join("?" for _ in unresolved)
        await sql.execute(
            f"SELECT user_id, first_name, last_name, updated_at FROM user_profiles "
            f"WHERE user_id IN ({placeholders})",
            tuple(unresolved),
        )
        for row in await sql.fetchall():
            name = f"{row[1]} {row[2]}".strip()
            _vk_name_cache[int(row[0])] = (name, float(row[3]))
            if now - float(row[3]) < PROFILE_CACHE_TTL:
                result[int(row[0])] = name
        unresolved = [item for item in unresolved if item not in result]

    if unresolved:
        try:
            # ДОБАВЛЕН ПАРАМЕТР lang="ru" для принудительного возврата на русском
            profiles = await bot.api.users.get(user_ids=unresolved, lang="ru")
            await cache_vk_profiles(profiles)
            for profile in profiles:
                result[int(profile.id)] = f"{profile.first_name} {profile.last_name}".strip()
        except Exception:
            pass
        for user_id in unresolved:
            cached = _vk_name_cache.get(user_id)
            if cached:
                result[user_id] = cached[0]
    for user_id in ids:
        result.setdefault(user_id, "Удалённый профиль")
    return result


async def get_vk_name(user_id: int) -> str:
    if user_id < 0:
        return "Бот"
    return (await get_vk_names([user_id])).get(user_id, "Удалённый профиль")

async def ensure_bot_chat_access(chat_id: int, peer_id: int) -> bool:
    """Check bot chat privileges at most once per ten minutes."""
    checked_at = _chat_access_cache.get(chat_id, 0)
    if time.time() - checked_at < 600:
        return True
    try:
        members = await bot.api.messages.get_conversation_members(peer_id=peer_id)
        payload = json.loads(members.json())
        await cache_vk_profiles(payload.get("profiles", []))
        _chat_access_cache[chat_id] = time.time()
        return True
    except Exception:
        return False

async def get_user_name(user_id=int, chat_id=int):
    return await get_vk_name(user_id)

async def user_mention(user_id: int) -> str:
    if int(user_id) < 0:
        return "Бот"
    return f"@id{int(user_id)} ({await get_vk_name(int(user_id))})"

def alternative_commands_text(role: int) -> str:
    lines = ["Альтернативные команды"]
    for level, commands in ALT_COMMANDS.items():
        if level <= int(role):
            lines.extend(commands)
    return "\n".join(lines)

def help_commands_text(role: int) -> str:
    lines = [f"Список доступных команд\n\n"]
    for level, commands in HELP_COMMANDS.items():
        if level <= int(role):
            lines.extend(commands)
    return "\n".join(lines)

def private_menu_keyboard() -> Keyboard:
    return (
        Keyboard(inline=True)
        .add(Callback("Мой профиль", {"command": "private_profile"}), color=KeyboardButtonColor.PRIMARY)
        .add(Callback("Мои беседы", {"command": "private_chats"}), color=KeyboardButtonColor.PRIMARY)
        .row()
        .add(Callback("Доступные команды", {"command": "private_commands"}), color=KeyboardButtonColor.PRIMARY)
        .row()
        .add(
            Callback("Активность бота", {"command": "bot_activity"}),
            color=KeyboardButtonColor.POSITIVE,
        )
        .add(
            Callback("Информация о сервере", {"command": "server_info"}),
            color=KeyboardButtonColor.NEGATIVE,
        )
        .row()
        .add(Callback("Разработчик", {"command": "private_developer"}), color=KeyboardButtonColor.SECONDARY)
    )

def bot_uptime_text() -> str:
    seconds = max(0, int(time.monotonic() - BOT_STARTED_AT))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = []
    if days:
        parts.append(f"{days} д.")
    if hours or days:
        parts.append(f"{hours} ч.")
    parts.extend((f"{minutes} мин.", f"{seconds} сек."))
    return "✅ Бот активен\nВремя непрерывной работы: " + " ".join(parts)

def private_welcome_text() -> str:
    return (
        "TAHSHKENT HELPER — бот для управления и модерации бесед ВКонтакте.\n\n"
        "Он помогает управлять ролями, предупреждениями, блокировками, "
        "никами, антифлудом и связанными беседами сервера.\n\n"
        "Разработчик: @qq_joseph (qq_joseph)\n\n"
        "Выберите нужный раздел с помощью кнопок ниже."
    )

async def private_profile_text(user_id: int) -> str:
    await sql.execute(
        "SELECT MAX(level), COUNT(DISTINCT chat_id) FROM permissions WHERE user_id = ?",
        (user_id,),
    )
    level, chat_count = await sql.fetchone() or (0, 0)
    if await is_global_manager(user_id):
        level = 6
    return (
        f"Мой профиль\n\nПользователь: {await user_mention(user_id)}\n"
        f"Высшая роль: {ROLE_NAMES.get(int(level or 0), ROLE_NAMES[0])}\n"
        f"Бесед с назначенной ролью: {int(chat_count or 0)}"
    )

async def private_chats_text(user_id: int) -> str:
    global_manager = await is_global_manager(user_id)
    if global_manager:
        await sql.execute(
            "SELECT chat_id, chat_title, in_pull, 6 FROM chats "
            "ORDER BY chat_title LIMIT 30"
        )
    else:
        await sql.execute(
            "SELECT DISTINCT c.chat_id, c.chat_title, c.in_pull, "
            "COALESCE(p.level, 0) FROM chats c "
            "LEFT JOIN permissions p ON p.chat_id = c.chat_id AND p.user_id = ? "
            "WHERE p.user_id IS NOT NULL OR c.owner_id = ? "
            "ORDER BY c.chat_title LIMIT 30",
            (user_id, user_id),
        )
    rows = await sql.fetchall()
    if not rows:
        return "Мои беседы\n\nБеседы пока не найдены."
    lines = ["Мои беседы", ""]
    for number, row in enumerate(rows, 1):
        level = 6 if global_manager else int(row[3] or 0)
        server = f"сервер {row[2]}" if int(row[2] or 0) else "без сервера"
        lines.append(f"{number}. {row[1]} — {ROLE_NAMES[level]} — {server}")
    return "\n".join(lines)

async def private_commands_text(user_id: int) -> str:
    await sql.execute("SELECT MAX(level) FROM permissions WHERE user_id = ?", (user_id,))
    row = await sql.fetchone()
    level = int(row[0] or 0) if row else 0
    if await is_global_manager(user_id):
        level = 6
    return help_commands_text(level)

async def is_nick(user_id=int, chat_id=int):
    await sql.execute(f"SELECT nick FROM nicks_{chat_id} WHERE user_id = {user_id}")
    if await sql.fetchone() == None: return False
    else: return True

async def setnick(user_id=int, chat_id=int, nick=str):
    await sql.execute(f"SELECT nick FROM nicks_{chat_id} WHERE user_id = {user_id}")
    if await sql.fetchone() == None:
        await sql.execute(f"INSERT INTO nicks_{chat_id} VALUES (?, ?)", (user_id, nick))
        await database.commit()
    else:
        await sql.execute(f"UPDATE nicks_{chat_id} SET nick = ? WHERE user_id = ?", (nick, user_id))
        await database.commit()

async def rnick(user_id=int, chat_id=int):
    await sql.execute(f"DELETE FROM nicks_{chat_id} WHERE user_id = {user_id}")
    await database.commit()

async def equals_roles(user_id_sender=int, user_id_two=int, chat_id=int):
    if await get_role(user_id_sender, chat_id) > await get_role(user_id_two, chat_id):
        return 2
    elif await get_role(user_id_sender, chat_id) == await get_role(user_id_two, chat_id):
        return 1
    else: return 0

async def get_acc(chat_id=int, nick=str):
    await sql.execute(f"SELECT user_id FROM nicks_{chat_id} WHERE nick = ?", (nick,))
    fetch = await sql.fetchone()
    if fetch == None: return False
    else: return fetch[0]

async def get_nick(user_id=int, chat_id=int):
    await sql.execute(f"SELECT nick FROM nicks_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch == None: return False
    else: return fetch[0]

async def nlist(chat_id=int, page=int):
    await sql.execute(f"SELECT * FROM nicks_{chat_id}")
    fetch = await sql.fetchall()
    nicks = []
    gi = 0
    max_nicks = settings.nicks_max
    page_rows = []
    for i in fetch:
        gi = gi + 1
        if page*max_nicks >= gi and page*max_nicks-max_nicks < gi:
            page_rows.append((gi, i))
    names = await get_vk_names([row[1][0] for row in page_rows])
    for position, row in page_rows:
        nicks.append(f'{position}) @id{row[0]} ({names[row[0]]}) — {row[1]}')
    return nicks

async def nonick(chat_id=int, page=int):
    await sql.execute(f"SELECT * FROM nicks_{chat_id}")
    fetch = await sql.fetchall()
    nicks = []
    for i in fetch:
        nicks.append(i[0])

    gi = 0
    nonick = []
    max_nonick = settings.nonick_max
    users = await bot.api.messages.get_conversation_members(peer_id=2000000000+chat_id)
    users = json.loads(users.json())
    await cache_vk_profiles(users.get("profiles", []))
    for i in users["profiles"]:
        if not i['id'] in nicks:
            gi = gi + 1
            if page*max_nonick >= gi and page*max_nonick-max_nonick < gi:
                nonick.append(f"{gi}) @id{i['id']} ({i['first_name']} {i['last_name']})")

    return nonick

async def warn(chat_id=int, user_id=int, moder=int, reason=str):
    actualy_warns = await get_warns(user_id, chat_id)
    date = time.time()
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    await sql.execute(f"INSERT INTO warnhistory_{chat_id} VALUES (?, {actualy_warns+1}, ?, ?, {date}, '{date_string}')",(user_id, moder, reason))
    await database.commit()
    if actualy_warns < 1:
        await sql.execute(f"INSERT INTO warns_{chat_id} VALUES (?, 1, ?, ?, {date}, '{date_string}')", (user_id, moder, reason))
        await database.commit()
        return 1
    else:
        await sql.execute(f"UPDATE warns_{chat_id} SET user_id = ?, count = ?, moder = ?, reason = ?, date = {date}, date_string = '{date_string}' WHERE user_id = {user_id}", (user_id, actualy_warns+1, moder, reason))
        await database.commit()
        return actualy_warns+1

async def clear_warns(chat_id=int, user_id=int):
    await sql.execute(f"DELETE FROM warns_{chat_id} WHERE user_id = {user_id}")
    await database.commit()

async def unwarn(chat_id=int, user_id=int):
    warns = await get_warns(user_id, chat_id)
    if warns < 2: await clear_warns(chat_id, user_id)
    else:
        await sql.execute(f"UPDATE warns_{chat_id} SET count = {warns-1} WHERE user_id = {user_id}")
        await database.commit()

    return warns-1

async def gwarn(user_id=int, chat_id=int):
    await sql.execute(f"SELECT * FROM warns_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch == None: return False
    else:
        return {
            'count': fetch[1],
            'moder': fetch[2],
            'reason': fetch[3],
            'time': fetch[5]
        }

async def warnhistory(user_id=int, chat_id=int):
    await sql.execute(f"SELECT * FROM warnhistory_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchall()
    warnhistory_mass = []
    gi = 0
    if fetch == None: return False
    else:
        names = await get_vk_names([i[2] for i in fetch if int(i[2]) > 0])
        for i in fetch:
            gi = gi + 1
            moder_name = names.get(i[2], "Бот")
            warnhistory_mass.append(f"{gi}) @id{i[2]} ({moder_name}) | {i[3]} | {i[5]}")

    return warnhistory_mass

async def warnlist(chat_id=int):
    await sql.execute(f"SELECT * FROM warns_{chat_id}")
    fetch = await sql.fetchall()
    if not fetch:
        return False
    warns = []
    gi = 0
    names = await get_vk_names(
        [identifier for row in fetch for identifier in (row[0], row[2]) if int(identifier) > 0]
    )
    for i in fetch:
        gi = gi + 1
        user_name = names.get(i[0], "Удалённый профиль")
        moder_name = names.get(i[2], "Бот")
        warns.append(f"{gi}) @id{i[0]} ({user_name}) | {i[3]} | @id{i[2]} ({moder_name}) | {i[1]}/3 | {i[5]}")

    return warns

async def staff(chat_id=int):
    await sql.execute(
        "SELECT p.user_id, p.level FROM permissions p "
        "LEFT JOIN global_managers gm ON gm.user_id = p.user_id AND gm.level = 2 "
        "WHERE p.chat_id = ? AND gm.user_id IS NULL",
        (chat_id,),
    )
    fetch = await sql.fetchall()
    names = await get_vk_names([row[0] for row in fetch])
    grouped = {level: [] for level in range(1, 7)}
    for user_id, level in fetch:
        if int(level) in grouped:
            grouped[int(level)].append(f'@id{user_id} ({names.get(user_id, "Удалённый профиль")})')

    return {
        'moders': grouped[1],
        'stmoders': grouped[2],
        'admins': grouped[3],
        'stadmins': grouped[4],
        'deputy_chiefs': grouped[5],
        'chiefs': grouped[6],
    }

async def mute(user_id=int, chat_id=int, moder=int, reason=str, mute_time=int):
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    await sql.execute(f"INSERT INTO mutes_{chat_id} VALUES (?, ?, ?, ?, ?, ?)", (user_id, moder, reason, time.time(), date_string, mute_time))
    await database.commit()
    _mute_cache[(int(user_id), int(chat_id))] = ({
        'moder': moder, 'reason': reason, 'date': date_string, 'time': mute_time,
        '_expires': datetime.now() + timedelta(minutes=mute_time),
    }, time.time())

async def get_mute(user_id=int, chat_id=int):
    cache_key = (int(user_id), int(chat_id))
    cached = _mute_cache.get(cache_key)
    if cached and time.time() - cached[1] < 5:
        value = cached[0]
        if not value:
            return False
        if datetime.now() <= value['_expires']:
            return value
    await sql.execute(f"SELECT * FROM mutes_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()

    if fetch == None:
        _mute_cache[cache_key] = (False, time.time())
        return False
    do_time = datetime.fromisoformat(fetch[4]) + timedelta(minutes=fetch[5])
    if datetime.now() > do_time:
        await unmute(user_id, chat_id)
        return False
    result = {
        'moder': fetch[1],
        'reason': fetch[2],
        'date': fetch[4],
        'time': fetch[5],
        '_expires': do_time,
    }
    _mute_cache[cache_key] = (result, time.time())
    return result

async def unmute(user_id=int, chat_id=int):
    await sql.execute(f"DELETE FROM mutes_{chat_id} WHERE user_id = {user_id}")
    await database.commit()
    _mute_cache[(int(user_id), int(chat_id))] = (False, time.time())

async def mutelist(chat_id=int):
    await sql.execute(f"SELECT * FROM mutes_{chat_id}")
    fetch = await sql.fetchall()
    mutes = []
    if fetch==None: return False
    else:
        ids = [row[0] for row in fetch]
        ids.extend(int(row[1]) for row in fetch if str(row[1]).lstrip('-').isdigit() and int(row[1]) > 0)
        names = await get_vk_names(ids)
        for i in fetch:
            do_time = datetime.fromisoformat(i[4]) + timedelta(minutes=i[5])
            if datetime.now() > do_time:
                await sql.execute(
                    f"DELETE FROM mutes_{chat_id} WHERE user_id = ?", (i[0],)
                )
                _mute_cache[(int(i[0]), int(chat_id))] = (False, time.time())
                continue
            mute_time = str(do_time).split('.')[0]
            try:
                int(i[1])
                user_name = names.get(i[0], "Удалённый профиль")
                moder_name = names.get(int(i[1]), "Бот")
                mutes.append(f"@id{i[0]} ({user_name}) | {i[2]} | @id{i[1]} ({moder_name}) | До: {mute_time}")
            except (TypeError, ValueError):
                user_name = names.get(i[0], "Удалённый профиль")
                mutes.append(f"@id{i[0]} ({user_name}) | {i[2]} | Бот | До: {mute_time}")

    return mutes

async def checkMute(chat_id=int, user_id=int):
    await sql.execute(f"SELECT * FROM mutes_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if not fetch == None:
        do_time = datetime.fromisoformat(fetch[4]) + timedelta(minutes=fetch[5])
        if datetime.now() > do_time:
            await sql.execute(f"DELETE FROM mutes_{chat_id} WHERE user_id = {user_id}")
            await database.commit()
            _mute_cache[(int(user_id), int(chat_id))] = (False, time.time())
            return True
        else: return False
    return False

async def check_quit(chat_id=int):
    return bool((await get_chat_settings_cached(chat_id))["silence"])

async def get_chat_settings_cached(chat_id: int) -> dict:
    cached = _chat_settings_cache.get(int(chat_id))
    if cached and time.time() - cached[1] < 15:
        return cached[0]
    await sql.execute(
        "SELECT `filter`, antiflood, silence, chat_type FROM chats WHERE chat_id = ?",
        (chat_id,),
    )
    row = await sql.fetchone()
    result = {
        "filter": int(row[0]) if row else 0,
        "antiflood": int(row[1]) if row else 0,
        "silence": int(row[2]) if row else 0,
        "chat_type": row[3] if row and row[3] in CHAT_TYPES else "helper",
    }
    _chat_settings_cache[int(chat_id)] = (result, time.time())
    return result

async def get_chat_type(chat_id: int) -> str:
    return (await get_chat_settings_cached(chat_id))["chat_type"]

async def set_chat_type(chat_id: int, chat_type: str):
    if chat_type not in CHAT_TYPES:
        raise ValueError("Unknown chat type")
    options = CHAT_TYPES[chat_type]
    await sql.execute(
        "UPDATE chats SET chat_type = ?, antiflood = ?, silence = ?, invite_kick = ? "
        "WHERE chat_id = ?",
        (chat_type, options["antiflood"], options["silence"], options["invite_kick"], chat_id),
    )
    await database.commit()
    _chat_settings_cache.pop(int(chat_id), None)

async def set_chat_title(chat_id: int, title: str):
    clean_title = str(title or "Беседа").strip()[:255] or "Беседа"
    await sql.execute(
        "UPDATE chats SET chat_title = ? WHERE chat_id = ?",
        (clean_title, chat_id),
    )
    await database.commit()

async def get_silence_min_role(chat_id: int) -> int:
    return int(CHAT_TYPES[await get_chat_type(chat_id)]["silence_role"])

async def get_banwords(chat_id=int):
    await sql.execute(f"SELECT * FROM banwords_{chat_id}")
    banwords = []
    fetch = await sql.fetchall()
    for i in fetch:
        banwords.append(i[0])

    return banwords

async def clear(user_id=int, chat_id=int, group_id=int, peer_id=int):
    await sql.execute(f"SELECT cmid FROM messages_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchall()
    cmids = []
    gi = 0
    for i in fetch:
        gi = gi + 1
        if gi <= 199:
            cmids.append(i[0])
    try: await bot.api.messages.delete(group_id=group_id, peer_id=peer_id, delete_for_all=True, cmids=cmids)
    except: pass

    await sql.execute(f"DELETE FROM messages_{chat_id} WHERE user_id = {user_id}")
    await database.commit()

async def new_message(user_id=int, message_id=int, cmid=int, chat_id=int):
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    await sql.execute(f"INSERT INTO messages_{chat_id} VALUES (?, ?, ?, ?, ?)", (user_id, time.time(), date_string, message_id, cmid))
    await database.commit()

async def checkban(user_id=int, chat_id=int):
    await sql.execute(f"SELECT * FROM bans_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch is not None:
        return {
            'moder': fetch[1],
            'reason': fetch[2],
            'date': fetch[4]
        }
    await sql.execute("SELECT owner_id, in_pull FROM chats WHERE chat_id = ?", (chat_id,))
    chat = await sql.fetchone()
    if chat is None or not chat[1]:
        return False
    await sql.execute(
        "SELECT moder_id, reason, date_string FROM server_bans "
        "WHERE owner_id = ? AND server_id = ? AND user_id = ? "
        "ORDER BY date DESC LIMIT 1",
        (chat[0], chat[1], user_id),
    )
    server_ban_row = await sql.fetchone()
    if server_ban_row is None:
        return False
    return {
        'moder': server_ban_row[0],
        'reason': server_ban_row[1],
        'date': server_ban_row[2],
    }

async def ban(user_id=int, moder=int, chat_id=int, reason=str):
    await sql.execute(f"SELECT user_id FROM bans_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    if fetch == None:
        await sql.execute(f"INSERT INTO bans_{chat_id} VALUES (?, ?, ?, ?, ?)", (user_id, moder, reason, time.time(), date_string))
        await database.commit()
    else:
        await sql.execute(f"DELETE FROM bans_{chat_id} WHERE user_id = {user_id}")
        await sql.execute(f"INSERT INTO bans_{chat_id} VALUES (?, ?, ?, ?, ?)",(user_id, moder, reason, time.time(), date_string))
        await database.commit()

async def unban(user_id=int, chat_id=int):
    await sql.execute(f"DELETE FROM bans_{chat_id} WHERE user_id = {user_id}")
    await database.commit()

async def roleG(user_id=int, chat_id=int, role=int):
    if int(role) < 0 or int(role) > 6:
        raise ValueError("Invalid role level")
    await sql.execute(
        "SELECT owner_id, in_pull FROM chats WHERE chat_id = ?", (chat_id,)
    )
    scope = await sql.fetchone()
    target_chats = [int(chat_id)]
    if scope and int(scope[1] or 0) > 0:
        await sql.execute(
            "SELECT chat_id FROM chats WHERE owner_id = ? AND in_pull = ?",
            (scope[0], scope[1]),
        )
        target_chats = [int(row[0]) for row in await sql.fetchall()] or target_chats
    for target_chat in target_chats:
        await sql.execute(
            "DELETE FROM permissions WHERE chat_id = ? AND user_id = ?",
            (target_chat, user_id),
        )
        if int(role) > 0:
            await sql.execute(
                "INSERT INTO permissions (chat_id, user_id, level) VALUES (?, ?, ?)",
                (target_chat, user_id, role),
            )
        _role_cache.pop((int(user_id), target_chat), None)
    await database.commit()

async def banlist(chat_id=int):
    await sql.execute(f"SELECT * FROM bans_{chat_id}")
    fetch = await sql.fetchall()
    banlist = []
    names = await get_vk_names(
        [identifier for row in fetch for identifier in (row[0], row[1]) if int(identifier) > 0]
    )
    for i in fetch:
        user_name = names.get(i[0], "Удалённый профиль")
        moder_name = names.get(i[1], "Бот")
        banlist.append(f"@id{i[0]} ({user_name}) | {i[2]} | @id{i[1]} ({moder_name}) | {i[4]}")

    return banlist

async def quiet(chat_id=int):
    await sql.execute(f"SELECT silence FROM chats WHERE chat_id = {chat_id}")
    result = (await sql.fetchone())[0]
    if not await get_logic(result):
        await sql.execute(f"UPDATE chats SET silence = 1 WHERE chat_id = {chat_id}")
        await database.commit()
        _chat_settings_cache.pop(int(chat_id), None)
        return True
    else:
        await sql.execute(f"UPDATE chats SET silence = 0 WHERE chat_id = {chat_id}")
        await database.commit()
        _chat_settings_cache.pop(int(chat_id), None)
        return False

async def get_pull_chats(chat_id=int):
    await sql.execute(f"SELECT owner_id, in_pull FROM chats WHERE chat_id = {chat_id}")
    fetch = await sql.fetchone()
    if fetch == None: return False
    if not await get_logic(fetch[1]): return False
    await sql.execute("SELECT chat_id FROM chats WHERE owner_id = ? AND in_pull = ?", (fetch[0], fetch[1]))
    result = []
    fetch2 = await sql.fetchall()
    for i in fetch2:
        result.append(i[0])

    return result

async def _replace_table_rows(table: str, rows: list[tuple]):
    """Replace a synchronized table with an already consolidated snapshot."""
    match = re.fullmatch(r"([a-z_]+)_(\d+)", table)
    if not match:
        raise ValueError("Invalid synchronized table name")
    base_table, chat_id = match.group(1), int(match.group(2))
    if base_table not in {
        "permissions", "nicks", "bans", "warns", "mutes", "banwords",
        "warnhistory", "punishments",
    }:
        raise ValueError("Unsupported synchronized table")
    await sql.execute(f"DELETE FROM {base_table} WHERE chat_id = ?", (chat_id,))
    # One round trip per chunk instead of one MySQL request per record.
    for offset in range(0, len(rows), 250):
        chunk = rows[offset:offset + 250]
        width = len(chunk[0]) + 1
        placeholders = ", ".join(
            "(" + ", ".join("?" for _ in range(width)) + ")" for _ in chunk
        )
        parameters = tuple(
            value for row in chunk for value in (chat_id, *row)
        )
        await sql.execute(
            f"INSERT INTO {base_table} VALUES {placeholders}", parameters
        )

async def sync_server_data(chat_id: int) -> dict[str, int]:
    """Merge shared moderation state across chats in the same owner/server group."""
    linked = await get_pull_chats(chat_id)
    chats = list(dict.fromkeys((linked or []) + [chat_id]))
    for linked_chat in chats:
        await ensure_chat_tables(linked_chat)
        await sql.execute(
            "UPDATE chats SET welcome_text = ? WHERE chat_id = ? "
            "AND welcome_text = ?",
            (DEFAULT_WELCOME, linked_chat, "Добро пожаловать, уважаемый %i пользователь!"),
        )

    # A role can only become stronger during a merge. For mutable records the
    # newest timestamp wins. The current chat wins nickname conflicts.
    roles: dict[int, tuple] = {}
    nicks: dict[int, tuple] = {}
    bans: dict[int, tuple] = {}
    warns: dict[int, tuple] = {}
    mutes: dict[int, tuple] = {}
    ban_words: set[tuple] = set()
    warn_history: set[tuple] = set()
    punishments: set[tuple] = set()

    scan_order = [item for item in chats if item != chat_id] + [chat_id]
    for source_chat in scan_order:
        await sql.execute(f"SELECT * FROM permissions_{source_chat}")
        for row in await sql.fetchall():
            previous = roles.get(row[0])
            if previous is None or row[1] > previous[1]:
                roles[row[0]] = row

        await sql.execute(f"SELECT * FROM nicks_{source_chat}")
        for row in await sql.fetchall():
            nicks[row[0]] = row

        for name, target, date_index in (
            ("bans", bans, 3), ("warns", warns, 4), ("mutes", mutes, 3)
        ):
            await sql.execute(f"SELECT * FROM {name}_{source_chat}")
            for row in await sql.fetchall():
                previous = target.get(row[0])
                if previous is None or float(row[date_index]) >= float(previous[date_index]):
                    target[row[0]] = row

        await sql.execute(f"SELECT * FROM banwords_{source_chat}")
        ban_words.update(await sql.fetchall())
        await sql.execute(f"SELECT * FROM warnhistory_{source_chat}")
        warn_history.update(await sql.fetchall())
        await sql.execute(f"SELECT * FROM punishments_{source_chat}")
        punishments.update(await sql.fetchall())

    snapshots = {
        "permissions": list(roles.values()),
        "nicks": list(nicks.values()),
        "bans": list(bans.values()),
        "warns": list(warns.values()),
        "mutes": list(mutes.values()),
        "banwords": list(ban_words),
        "warnhistory": list(warn_history),
        "punishments": list(punishments),
    }
    for destination_chat in chats:
        for name, rows in snapshots.items():
            await _replace_table_rows(f"{name}_{destination_chat}", rows)
    await database.commit()
    for cache_key in list(_role_cache):
        if cache_key[1] in chats:
            _role_cache.pop(cache_key, None)
    for cache_key in list(_mute_cache):
        if cache_key[1] in chats:
            _mute_cache.pop(cache_key, None)
    return {"chats": len(chats), **{name: len(rows) for name, rows in snapshots.items()}}

async def get_pull_id(chat_id=int):
    await sql.execute(f"SELECT in_pull FROM chats WHERE chat_id = {chat_id}")
    fetch = await sql.fetchone()
    return fetch[0]

async def server_ban(user_id: int, moder_id: int, chat_id: int, reason: str):
    await sql.execute("SELECT owner_id, in_pull FROM chats WHERE chat_id = ?", (chat_id,))
    scope = await sql.fetchone()
    if scope is None or not scope[1]:
        raise ValueError("Chat is not linked to a server")
    owner_id, server_id = scope
    date_string = str(datetime.now()).split('.')[0]
    await sql.execute(
        "DELETE FROM server_bans WHERE owner_id = ? AND server_id = ? AND user_id = ?",
        (owner_id, server_id, user_id),
    )
    await sql.execute(
        "INSERT INTO server_bans "
        "(owner_id, server_id, user_id, moder_id, reason, date, date_string) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (owner_id, server_id, user_id, moder_id, reason, time.time(), date_string),
    )
    await database.commit()

async def server_unban(user_id: int, chat_id: int):
    await sql.execute("SELECT owner_id, in_pull FROM chats WHERE chat_id = ?", (chat_id,))
    scope = await sql.fetchone()
    if scope is not None and scope[1]:
        await sql.execute(
            "DELETE FROM server_bans WHERE owner_id = ? AND server_id = ? AND user_id = ?",
            (scope[0], scope[1], user_id),
        )
        await database.commit()

async def rnickall(chat_id=int):
    await sql.execute(f"DELETE FROM nicks_{chat_id}")
    await database.commit()

async def banwords(slovo=str, delete=bool, chat_id=int):
    if delete:
        await sql.execute(f"DELETE FROM banwords_{chat_id} WHERE banword = ?", (slovo, ))
        await database.commit()
    else:
        await sql.execute(f"SELECT * FROM banwords_{chat_id} WHERE banword = ?", (slovo, ))
        fetch = await sql.fetchone()
        if fetch == None:
            await sql.execute(f"INSERT INTO banwords_{chat_id} VALUES (?)", (slovo,))
            await database.commit()

async def get_filter(chat_id=int):
    return bool((await get_chat_settings_cached(chat_id))["filter"])

async def set_filter(chat_id=int, value=int):
    await sql.execute("UPDATE chats SET `filter` = ? WHERE chat_id = ?", (value, chat_id))
    await database.commit()
    _chat_settings_cache.pop(int(chat_id), None)

async def get_antiflood(chat_id=int):
    return bool((await get_chat_settings_cached(chat_id))["antiflood"])

async def set_antiflood(chat_id=int, value=int):
    await sql.execute("UPDATE chats SET antiflood = ? WHERE chat_id = ?", (value, chat_id))
    await database.commit()
    _chat_settings_cache.pop(int(chat_id), None)

async def get_spam(user_id=int, chat_id=int):
    await sql.execute(f"SELECT date_string FROM messages_{chat_id}  WHERE user_id = {user_id} ORDER BY date_string DESC LIMIT 3")
    fetch = await sql.fetchall()
    list_messages = []
    for i in fetch:
        list_messages.append(datetime.fromisoformat(i[0]))
    if len(list_messages) < 3:
        return False

    if list_messages[0] - list_messages[2] < timedelta(seconds=2): return True
    else: return False

async def set_welcome(chat_id=int, text=int):
    await sql.execute("UPDATE chats SET welcome_text = ? WHERE chat_id = ?", (text, chat_id))
    await database.commit()

async def get_welcome(chat_id=int):
    await sql.execute("SELECT welcome_text FROM chats WHERE chat_id = ?", (chat_id, ))
    fetch = await sql.fetchone()
    if str(fetch[0]).lower().strip() == "off": return False
    else: return str(fetch[0])

async def invite_kick(chat_id=int, change=None):
    await sql.execute("SELECT invite_kick FROM chats WHERE chat_id = ?", (chat_id, ))
    fetch = await sql.fetchone()
    if not change == None:
        if await get_logic(fetch[0]):
            await sql.execute("UPDATE chats SET invite_kick = 0 WHERE chat_id = ?", (chat_id, ))
            await database.commit()
            return False
        else:
            await sql.execute("UPDATE chats SET invite_kick = 1 WHERE chat_id = ?", (chat_id,))
            await database.commit()
            return True
    else:
        return await get_logic(fetch[0])

async def leave_kick(chat_id=int, change=None):
    await sql.execute("SELECT leave_kick FROM chats WHERE chat_id = ?", (chat_id,))
    fetch = await sql.fetchone()
    if fetch == None: return False
    if change == None: return await get_logic(fetch[0])
    if await get_logic(fetch[0]):
        await sql.execute("UPDATE chats SET leave_kick = 0 WHERE chat_id = ?", (chat_id,))
        await database.commit()
        return False
    else:
        await sql.execute("UPDATE chats SET leave_kick = 1 WHERE chat_id = ?", (chat_id,))
        await database.commit()
        return True

async def message_stats(user_id=int, chat_id=int):
    try:
        await sql.execute(
            f"SELECT COUNT(*), MAX(date_string) FROM messages_{chat_id} WHERE user_id = ?",
            (user_id,),
        )
        row = await sql.fetchone()
        return {
            'count': int(row[0]) if row else 0,
            'last': row[1] if row and row[1] else 0,
        }
    except Exception:
        return {'count': 0, 'last': 0}

def format_moscow_time(value) -> str:
    if not value:
        return "Нет"
    try:
        moscow_time = datetime.fromisoformat(str(value)) + timedelta(hours=3)
        return f"{moscow_time:%Y-%m-%d %H:%M:%S} МСК (UTC+3)"
    except (TypeError, ValueError):
        return str(value)

async def user_statistics(user_id: int, chat_id: int) -> dict:
    role, warns, nick, messages, full_name = await asyncio.gather(
        get_role(user_id, chat_id),
        get_warns(user_id, chat_id),
        get_nick(user_id, chat_id),
        message_stats(user_id, chat_id),
        get_vk_name(user_id),
    )
    await sql.execute(
        "SELECT owner_id, in_pull FROM chats WHERE chat_id = ?",
        (chat_id,),
    )
    scope = await sql.fetchone()
    owner_id, server_id = scope if scope else (0, 0)

    await sql.execute(
        "SELECT "
        "(SELECT COUNT(DISTINCT chat_id) FROM bans WHERE user_id = ? AND chat_id IN "
        " (SELECT chat_id FROM chats WHERE owner_id = ? AND "
        " ((? > 0 AND in_pull = ?) OR chat_id = ?))), "
        "(SELECT COUNT(*) FROM bans WHERE chat_id = ? AND user_id = ?), "
        "(SELECT COUNT(*) FROM server_bans WHERE owner_id = ? AND server_id = ? "
        " AND user_id = ?), "
        "(SELECT COUNT(*) FROM bans WHERE user_id = ? AND chat_id IN "
        " (SELECT chat_id FROM chats WHERE owner_id = ? AND in_pull = ? "
        " AND chat_type = 'game'))",
        (
            user_id, owner_id, server_id, server_id, chat_id,
            chat_id, user_id,
            owner_id, server_id, user_id,
            user_id, owner_id, server_id,
        ),
    )
    block_row = await sql.fetchone() or (0, 0, 0, 0)
    block_count = int(block_row[0])
    local_ban = bool(block_row[1])
    server_ban_active = bool(server_id and block_row[2])
    player_chat_ban = bool(server_id and block_row[3])

    return {
        "user": f"@id{user_id} ({full_name})",
        "role": ROLE_NAMES.get(role, ROLE_NAMES[0]),
        "block_count": block_count,
        "server_ban": server_ban_active,
        "player_chat_ban": player_chat_ban,
        "warns": warns,
        "local_ban": local_ban,
        "nick": nick or "Нет",
        "messages": messages["count"],
        "last_message": format_moscow_time(messages["last"]),
    }

def format_user_statistics(stats: dict) -> str:
    yes_no = lambda value: "Да" if value else "Нет"
    return (
        f"Информация о {stats['user']}\n"
        f"Роль: {stats['role']}\n"
        f"Блокировок: {stats['block_count']}\n"
        f"Общая блокировка в чатах: {yes_no(stats['server_ban'])}\n"
        f"Общая блокировка в беседах игроков: {yes_no(stats['player_chat_ban'])}\n"
        f"Активные предупреждения: {stats['warns']}\n"
        f"Блокировка чата: {yes_no(stats['local_ban'])}\n"
        f"Ник: {stats['nick']}\n"
        f"Всего сообщений: {stats['messages']}\n"
        f"Последнее сообщение: {stats['last_message']}"
    )

async def format_ban_information(user_id: int, chat_id: int) -> str:
    target = await user_mention(user_id)
    await sql.execute(
        "SELECT owner_id, in_pull FROM chats WHERE chat_id = ?",
        (chat_id,),
    )
    scope = await sql.fetchone()
    owner_id, server_id = scope if scope else (0, 0)
    await sql.execute(
        "SELECT c.chat_id, c.chat_title, c.chat_type, b.moder, b.reason, b.date_string "
        "FROM bans b JOIN chats c ON c.chat_id = b.chat_id "
        "WHERE b.user_id = ? AND c.owner_id = ? AND "
        "((? > 0 AND c.in_pull = ?) OR c.chat_id = ?) "
        "ORDER BY b.date DESC",
        (user_id, owner_id, server_id, server_id, chat_id),
    )
    ban_rows = await sql.fetchall()

    await sql.execute(
        "SELECT COUNT(*) FROM server_bans WHERE owner_id = ? "
        "AND server_id = ? AND user_id = ?",
        (owner_id, server_id, user_id),
    )
    global_count = int((await sql.fetchone())[0]) if server_id else 0
    player_count = sum(1 for row in ban_rows if str(row[2]).lower() == "game")
    chat_count = len({row[0] for row in ban_rows})

    moderator_names = await get_vk_names(
        [row[3] for row in ban_rows if isinstance(row[3], int) and row[3] > 0]
    )
    lines = []
    for number, row in enumerate(ban_rows, 1):
        moderator = (
            f"@id{row[3]} ({moderator_names.get(row[3], 'Удалённый профиль')})"
            if isinstance(row[3], int) and row[3] > 0 else "Бот"
        )
        chat_kind = str(row[2] or "chat").upper()
        lines.append(
            f"{number}. {row[1]} | {chat_kind} | {moderator} | "
            f"{row[4]} | {format_moscow_time(row[5])}"
        )
    ban_details = "\n".join(lines) if lines else "Блокировки отсутствуют."
    global_status = "активна" if global_count else "отсутствует"
    player_status = "активна" if player_count else "отсутствует"
    return (
        f"Информация о блокировках {target}\n\n"
        f"Блокировка во всех беседах — {global_status} ({global_count})\n"
        f"Блокировка в беседах игроков — {player_status} ({player_count})\n\n"
        f"Количество бесед, в которых заблокирован пользователь: {chat_count}\n"
        "Информация о банах пользователя:\n\n"
        f"{ban_details}"
    )

async def set_pull(chat_id=int, value=int):
    await sql.execute(
        "UPDATE chats SET in_pull = ?, is_synced = 0 WHERE chat_id = ?",
        (value, chat_id),
    )
    await database.commit()

async def get_all_peerids():
    await sql.execute("SELECT peer_id FROM chats")
    fetch = await sql.fetchall()
    peer_ids = []
    for i in fetch:
        peer_ids.append(i[0])

    return peer_ids

async def add_punishment(chat_id=int, user_id=int):
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    await sql.execute(f"INSERT INTO punishments_{chat_id} VALUES (?, ?)", (user_id, date_string))
    await database.commit()

async def get_sliv(user_id=int, chat_id=int):
    await sql.execute(f"SELECT date FROM punishments_{chat_id}  WHERE user_id = {user_id} ORDER BY date DESC LIMIT 3")
    fetch = await sql.fetchall()
    list_messages = []
    for i in fetch:
        list_messages.append(datetime.fromisoformat(i[0]))
    if len(list_messages) < 3:
        return False

    if list_messages[0] - list_messages[2] < timedelta(seconds=6): return True
    else: return False

async def staff_zov(chat_id=int):
    await sql.execute(f"SElECT user_id FROM permissions_{chat_id}")
    fetch = await sql.fetchall()
    staff_zov_str = []
    for i in fetch:
        staff_zov_str.append(f"@id{i[0]} (⚜️)")

    return ''.join(staff_zov_str)

async def delete_message(group_id=int, peer_id=int, cmid=int):
    try: await bot.api.messages.delete(group_id=group_id, peer_id=peer_id, delete_for_all=True, cmids=cmid)
    except: pass

async def set_onwer(user=int, chat=int):
    await sql.execute("SELECT owner_id FROM chats WHERE chat_id = ?", (chat,))
    previous_owner = await sql.fetchone()
    await sql.execute("UPDATE chats SET owner_id = ? WHERE chat_id = ?", (user, chat))
    await database.commit()
    _role_cache.pop((int(user), int(chat)), None)
    if previous_owner:
        _role_cache.pop((int(previous_owner[0]), int(chat)), None)
