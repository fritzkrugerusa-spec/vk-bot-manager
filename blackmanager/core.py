
import asyncio
import re
import time
from datetime import datetime, timedelta
from urllib.request import urlopen

from vkbottle.bot import Bot, Message, rules
from vkbottle import Keyboard, Callback, KeyboardButtonColor, Text, GroupEventType, GroupTypes, User
import json

from .database import MySQLDatabase
from .settings import load_app_settings

settings = load_app_settings()
bot = Bot(token=settings.bot_token)

DEFAULT_WELCOME = (
    "%n, добро пожаловать в беседу!\n"
    "Не забудь прочитать закреплённое сообщение!\n"
    "Посмотреть ссылки на официальные ресурсы проекта: «/info»"
)
CHAT_TYPES = {
    "helper": {"title": "хелперов", "antiflood": 1, "silence": 0, "silence_role": 1},
    "adm": {"title": "администраторов", "antiflood": 1, "silence": 1, "silence_role": 3},
    "leader": {"title": "руководителей", "antiflood": 1, "silence": 1, "silence_role": 4},
}

async def get_logic(number = int):
    if number < 1: return False
    else: return True

async def getID(arg=str):
    arg_split = arg.split("|")
    if arg_split[0] == arg:
        try:
            cc_split = arg.split("k.com/")
            scr_split = await bot.api.utils.resolve_screen_name(cc_split[1])
            x = json.loads(scr_split.json())
            return int(x['object_id'])
        except: pass
        com_split = arg.split('vk.com/id')
        try:
            com_split[1]
            if com_split[1].isnumeric():
                return com_split[1]
            else:
                return False
        except:
            screen_split = arg.split('vk.com/')
            try:
                screen_split[1]
                scr_split = await bot.api.utils.resolve_screen_name(screen_split[1])
                ut_split = str(scr_split).split(' ')
                obj_split = ut_split[1].split("_id=")
                if not obj_split[1].isnumeric():
                    return False
                return obj_split[1]
            except:
                return False
    try:
        id_split = arg_split[0].split('id')
        return int(id_split[1])
    except:
        return False

async def get_registration_date(user_id=int):
    vk_link = f"https://vk.com/foaf.php?id={user_id}"
    try:
        def load_foaf() -> str:
            with urlopen(vk_link, timeout=3) as response:
                return response.read().decode("windows-1251")

        vk_xml = await asyncio.to_thread(load_foaf)
    except Exception:
        return "Неизвестно"

    parsed_xml = re.findall(r'created dc:date="(.*)"', vk_xml)
    for item in parsed_xml:
        sp_i = item.split('+')
        date_text = sp_i[0]  # строка с вашей датой

        PATTERN_IN1 = "%Y-%m-%dT%H:%M:%S"  # формат вашей даты
        PATTERN_OUT1 = "%B"  # формат даты, который вам нужен на выходе

        try:
            date1 = datetime.strptime(date_text, PATTERN_IN1)
        except ValueError:
            continue
        cp_date1 = datetime.strftime(date1, PATTERN_OUT1)

        locales = {"November": "ноября", "October": "октября", "September": "сентября", "August": "августа",
                   "July": "июля", "June": "июня", "May": "мая", "April": "апреля", "March": "марта",
                   "February": "февраля", "January": "января", "December": "декабря"}
        m = locales.get(cp_date1)

        PATTERN_IN = "%Y-%m-%dT%H:%M:%S"  # формат вашей даты
        PATTERN_OUT = f"%d-ого {m} 20%yг"  # формат даты, который вам нужен на выходе

        date = datetime.strptime(date_text, PATTERN_IN)
        cp_date = datetime.strftime(date, PATTERN_OUT)

        return cp_date

    return "Неизвестно"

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
    await sql.execute(f"SELECT * FROM chats WHERE chat_id = {chat_id}")
    if await sql.fetchone() == None: return False
    else: return True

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
        "invite_kick, leave_kick, `filter`, antiflood, silence, chat_type) "
        "VALUES (?, ?, ?, ?, 0, 0, 0, 0, 1, 0, 'helper')",
        (chat_id, peer_id, owner_id, DEFAULT_WELCOME),
    )
    await ensure_chat_tables(chat_id)
    await database.commit()

async def get_role(user_id = int, chat_id = int):
    await sql.execute(f"SELECT level FROM global_managers WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch is not None and fetch[0] == 2:
        return 6

    await sql.execute(f"SELECT owner_id FROM chats WHERE chat_id = {chat_id}")
    owner = await sql.fetchone()
    if owner is not None and owner[0] == user_id:
        return 5

    await sql.execute(f"SELECT level FROM permissions_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch is None:
        return 0
    return fetch[0]

async def get_warns(user_id=int, chat_id=int):
    await sql.execute(f"SELECT count FROM warns_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch == None: return 0
    else: return fetch[0]

async def get_vk_name(user_id: int) -> str:
    if user_id < 0:
        return "Бот"
    try:
        info = await bot.api.users.get(user_id)
        if info:
            return f"{info[0].first_name} {info[0].last_name}".strip()
    except Exception:
        pass
    return f"ID {user_id}"

async def get_user_name(user_id=int, chat_id=int):
    await sql.execute(f"SELECT nick FROM nicks_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if not fetch == None:
        return fetch[0]
    return await get_vk_name(user_id)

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
    for i in fetch:
        gi = gi + 1
        if page*max_nicks >= gi and page*max_nicks-max_nicks < gi:
            full_name = await get_vk_name(i[0])
            nicks.append(f'{gi}) @id{i[0]} ({full_name}) — {i[1]}')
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
        for i in fetch:
            gi = gi + 1
            moder_name = await get_user_name(i[2], chat_id)
            warnhistory_mass.append(f"{gi}) @id{i[2]} ({moder_name}) | {i[3]} | {i[5]}")

    return warnhistory_mass

async def warnlist(chat_id=int):
    await sql.execute(f"SELECT * FROM warns_{chat_id}")
    fetch = await sql.fetchall()
    if not fetch:
        return False
    warns = []
    gi = 0
    for i in fetch:
        gi = gi + 1
        user_name = await get_user_name(i[0], chat_id)
        moder_name = await get_user_name(i[2], chat_id)
        warns.append(f"{gi}) @id{i[0]} ({user_name}) | {i[3]} | @id{i[2]} ({moder_name}) | {i[1]}/3 | {i[5]}")

    return warns

async def staff(chat_id=int):
    await sql.execute(f"SELECT * FROM permissions_{chat_id}")
    fetch = await sql.fetchall()
    moders = []
    stmoders = []
    admins = []
    stadmins = []
    if fetch == None: return False
    for i in fetch:
        level = i[1]
        if level == 1: moders.append(f'@id{i[0]} ({await get_user_name(i[0], chat_id)})')
        elif level == 2: stmoders.append(f'@id{i[0]} ({await get_user_name(i[0], chat_id)})')
        elif level == 3: admins.append(f'@id{i[0]} ({await get_user_name(i[0], chat_id)})')
        elif level == 4: stadmins.append(f'@id{i[0]} ({await get_user_name(i[0], chat_id)})')

    return {
        'moders': moders,
        'stmoders': stmoders,
        'admins': admins,
        'stadmins': stadmins
    }

async def mute(user_id=int, chat_id=int, moder=int, reason=str, mute_time=int):
    cd = str(datetime.now()).split('.')
    date_string = cd[0]
    await sql.execute(f"INSERT INTO mutes_{chat_id} VALUES (?, ?, ?, ?, ?, ?)", (user_id, moder, reason, time.time(), date_string, mute_time))
    await database.commit()

async def get_mute(user_id=int, chat_id=int):
    await checkMute(chat_id, user_id)

    await sql.execute(f"SELECT * FROM mutes_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()

    if fetch == None: return False
    else:
        return {
            'moder': fetch[1],
            'reason': fetch[2],
            'date': fetch[4],
            'time': fetch[5]
        }

async def unmute(user_id=int, chat_id=int):
    await sql.execute(f"DELETE FROM mutes_{chat_id} WHERE user_id = {user_id}")
    await database.commit()

async def mutelist(chat_id=int):
    await sql.execute(f"SELECT * FROM mutes_{chat_id}")
    fetch = await sql.fetchall()
    mutes = []
    if fetch==None: return False
    else:
        for i in fetch:
            if not await checkMute(chat_id, i[0]):
                do_time = datetime.fromisoformat(i[4]) + timedelta(minutes=i[5])
                mute_time = str(do_time).split('.')[0]
                try:
                    int(i[1])
                    user_name = await get_user_name(i[0], chat_id)
                    moder_name = await get_user_name(int(i[1]), chat_id)
                    mutes.append(f"@id{i[0]} ({user_name}) | {i[2]} | @id{i[1]} ({moder_name}) | До: {mute_time}")
                except (TypeError, ValueError):
                    user_name = await get_user_name(i[0], chat_id)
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
            return True
        else: return False
    return False

async def check_quit(chat_id=int):
    await sql.execute(f"SELECT silence FROM chats WHERE chat_id = {chat_id}")
    fetch = await sql.fetchone()
    if fetch == None: return False
    else:
        return await get_logic(fetch[0])

async def get_chat_type(chat_id: int) -> str:
    await sql.execute("SELECT chat_type FROM chats WHERE chat_id = ?", (chat_id,))
    row = await sql.fetchone()
    value = row[0] if row else "helper"
    return value if value in CHAT_TYPES else "helper"

async def set_chat_type(chat_id: int, chat_type: str):
    if chat_type not in CHAT_TYPES:
        raise ValueError("Unknown chat type")
    options = CHAT_TYPES[chat_type]
    await sql.execute(
        "UPDATE chats SET chat_type = ?, antiflood = ?, silence = ? WHERE chat_id = ?",
        (chat_type, options["antiflood"], options["silence"], chat_id),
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
    await sql.execute(f"SElECT user_id FROM permissions_{chat_id} WHERE user_id = {user_id}")
    fetch = await sql.fetchone()
    if fetch == None:
        if role == 0: await sql.execute(f"DELETE FROM permissions_{chat_id} WHERE user_id = {user_id}")
        else: await sql.execute(f"INSERT INTO permissions_{chat_id} VALUES (?, ?)", (user_id, role))
    else:
        if role == 0: await sql.execute(f"DELETE FROM permissions_{chat_id} WHERE user_id = {user_id}")
        else: await sql.execute(f"UPDATE permissions_{chat_id} SET level = ? WHERE user_id = ?", (role, user_id))

    await database.commit()

async def banlist(chat_id=int):
    await sql.execute(f"SELECT * FROM bans_{chat_id}")
    fetch = await sql.fetchall()
    banlist = []
    for i in fetch:
        user_name = await get_user_name(i[0], chat_id)
        moder_name = await get_user_name(i[1], chat_id)
        banlist.append(f"@id{i[0]} ({user_name}) | {i[2]} | @id{i[1]} ({moder_name}) | {i[4]}")

    return banlist

async def quiet(chat_id=int):
    await sql.execute(f"SELECT silence FROM chats WHERE chat_id = {chat_id}")
    result = (await sql.fetchone())[0]
    if not await get_logic(result):
        await sql.execute(f"UPDATE chats SET silence = 1 WHERE chat_id = {chat_id}")
        await database.commit()
        return True
    else:
        await sql.execute(f"UPDATE chats SET silence = 0 WHERE chat_id = {chat_id}")
        await database.commit()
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
    await sql.execute(f"DELETE FROM {table}")
    for row in rows:
        placeholders = ", ".join("?" for _ in row)
        await sql.execute(f"INSERT INTO {table} VALUES ({placeholders})", row)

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
    await sql.execute(f"SELECT `filter` FROM chats WHERE chat_id = {chat_id}")
    fetch = await sql.fetchone()
    return await get_logic(fetch[0])

async def set_filter(chat_id=int, value=int):
    await sql.execute("UPDATE chats SET `filter` = ? WHERE chat_id = ?", (value, chat_id))
    await database.commit()

async def get_antiflood(chat_id=int):
    await sql.execute(f"SELECT antiflood FROM chats WHERE chat_id = {chat_id}")
    fetch = await sql.fetchone()
    return await get_logic(fetch[0])

async def set_antiflood(chat_id=int, value=int):
    await sql.execute("UPDATE chats SET antiflood = ? WHERE chat_id = ?", (value, chat_id))
    await database.commit()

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
        await sql.execute(f"SELECT date_string FROM messages_{chat_id} WHERE user_id = ?", (user_id, ))
        fetch_all = await sql.fetchall()
        await sql.execute(f"SELECT date_string FROM messages_{chat_id} WHERE user_id = ? ORDER BY date_string DESC LIMIT 1", (user_id,))
        fetch_last = await sql.fetchone()
        last = fetch_last[0]
        return {
            'count': len(fetch_all),
            'last': last
        }
    except: return {
        'count': 0,
        'last': 0
    }

async def set_pull(chat_id=int, value=int):
    await sql.execute("UPDATE chats SET in_pull = ? WHERE chat_id = ?", (value, chat_id))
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
    await sql.execute("UPDATE chats SET owner_id = ? WHERE chat_id = ?", (user, chat))
    await database.commit()
