"""VK chat actions and callback button handlers."""

from .core import *  # noqa: F403

BOT_ADDED_TEXT = (
    "Бот успешно добавлен в беседу.\n"
    "Выдайте боту права администратора и выполните /start.\n\n"
    "После активации выберите тип беседы командой /type."
)

def _is_this_bot(message: Message, member_id: int | None) -> bool:
    bot_id = -abs(message.group_id)
    return member_id == bot_id or message.from_id == bot_id

async def edit_callback_message(message: GroupTypes.MessageEvent, text: str, keyboard=None):
    """Update the message containing a callback button instead of posting a new one."""
    await bot.api.messages.edit(
        peer_id=message.object.peer_id,
        conversation_message_id=message.object.conversation_message_id,
        message=text,
        keyboard=keyboard,
    )

async def render_welcome(text: str, invited_user: int, inviter: int) -> str:
    invited_name = await get_vk_name(invited_user)
    inviter_name = await get_vk_name(inviter)
    return (
        text.replace('%u', f'@id{invited_user} ({invited_name})')
        .replace('%n', f'@id{invited_user} ({invited_name})')
        .replace('%i', f'@id{inviter} ({inviter_name})')
        .replace('%p', f'@id{inviter} ({inviter_name})')
    )

@bot.on.chat_message(rules.ChatActionRule("chat_kick_user"))
async def user_leave(message: Message) -> None:
    user_id = message.from_id
    chat_id = message.chat_id
    if not await check_chat(chat_id): return True
    if not await is_chat_ready(chat_id): return True
    if not message.action.member_id == message.from_id: return True
    if await leave_kick(chat_id):
        try: await bot.api.messages.remove_chat_user(chat_id, user_id)
        except: pass
        await message.answer(f"@id{user_id} ({await get_user_name(user_id, chat_id)}) вышел(-а) из беседы", disable_mentions=1)
    else:
        keyboard = (
            Keyboard(inline=True)
            .add(Callback("Исключить", {"command": "kick", "user": user_id, "chatId": chat_id}), color=KeyboardButtonColor.NEGATIVE)
        )
        await message.answer(f"@id{user_id} ({await get_user_name(user_id, chat_id)}) вышел(-а) из беседы", disable_mentions=1, keyboard=keyboard)

@bot.on.chat_message(rules.ChatActionRule("chat_invite_user_by_link"))
async def user_joined_link(message: Message) -> None:
    user_id = message.from_id
    chat_id = message.chat_id
    member_id = getattr(message.action, "member_id", None)
    if _is_this_bot(message, member_id):
        await message.answer(
            BOT_ADDED_TEXT, disable_mentions=1()
        )
        return True
    if not await check_chat(chat_id): return True
    if not await is_chat_ready(chat_id): return True
    if await invite_kick(chat_id) and await get_role(user_id, chat_id) < 1:
        try:
            await bot.api.messages.remove_chat_user(chat_id, user_id)
        except Exception:
            pass
        return True
    checkban_str = await checkban(user_id, chat_id)
    if checkban_str:
        try: await bot.api.messages.remove_chat_user(chat_id, user_id)
        except: pass
        user_name = await get_user_name(user_id, chat_id)
        moder_name = await get_user_name(checkban_str['moder'], chat_id)
        keyboard = (
            Keyboard(inline=True)
            .add(Callback("Снять бан", {"command": "unban", "user": user_id, "chatId": chat_id}),color=KeyboardButtonColor.POSITIVE)
        )
        await message.answer(f"@id{user_id} ({user_name}) заблокирован(-а) в этой беседе!\n\nИнформация о блокировке:\n@id{checkban_str['moder']} ({moder_name}) | {checkban_str['reason']} | {checkban_str['date']}",disable_mentions=1, keyboard=keyboard)
        return True

    welcome = await get_welcome(chat_id)
    if welcome:
        await message.answer(await render_welcome(welcome, user_id, user_id))

@bot.on.chat_message(rules.ChatActionRule("chat_invite_user"))
async def user_joined(message: Message) -> None:
    invited_user = message.action.member_id
    user_id = message.from_id
    chat_id = message.chat_id
    if _is_this_bot(message, invited_user):
        await message.answer(
            BOT_ADDED_TEXT, disable_mentions=1()
        )
        return True
    if not await check_chat(chat_id): return True
    if not await is_chat_ready(chat_id): return True
    if user_id == invited_user and await invite_kick(chat_id) and await get_role(user_id, chat_id) < 1:
        try:
            await bot.api.messages.remove_chat_user(chat_id, invited_user)
        except Exception:
            pass
        return True
    if user_id == invited_user:
        checkban_str = await checkban(invited_user, chat_id)
        if checkban_str:
            try:await bot.api.messages.remove_chat_user(chat_id, invited_user)
            except:pass
            invited_name = await get_user_name(invited_user, chat_id)
            moder_name = await get_user_name(checkban_str['moder'], chat_id)
            keyboard = (
                Keyboard(inline=True)
                .add(Callback("Снять бан", {"command": "unban", "user": invited_user, "chatId": chat_id}),color=KeyboardButtonColor.POSITIVE)
            )
            await message.answer(f"@id{invited_user} ({invited_name}) заблокирован(-а) в этой беседе!\n\nИнформация о блокировке:\n@id{checkban_str['moder']} ({moder_name}) | {checkban_str['reason']} | {checkban_str['date']}",disable_mentions=1, keyboard=keyboard)
            return True

        welcome = await get_welcome(chat_id)
        if welcome:
            await message.answer(await render_welcome(welcome, invited_user, user_id))
    else:
        if await get_role(user_id, chat_id) < 1 and await invite_kick(chat_id):
            try: await bot.api.messages.remove_chat_user(chat_id, invited_user)
            except: pass
            return True

        checkban_str = await checkban(invited_user, chat_id)
        if checkban_str:
            try: await bot.api.messages.remove_chat_user(chat_id, invited_user)
            except: pass
            invited_name = await get_user_name(invited_user, chat_id)
            moder_name = await get_user_name(checkban_str['moder'], chat_id)
            keyboard = (
                Keyboard(inline=True)
                .add(Callback("Снять бан", {"command": "unban", "user": invited_user, "chatId": chat_id}),
                     color=KeyboardButtonColor.POSITIVE)
            )
            await message.answer(f"@id{invited_user} ({invited_name}) заблокирован(-а) в этой беседе!\n\nИнформация о блокировке:\n@id{checkban_str['moder']} ({moder_name}) | {checkban_str['reason']} | {checkban_str['date']}", disable_mentions=1, keyboard=keyboard)
            return True

        welcome = await get_welcome(chat_id)
        if welcome:
            await message.answer(await render_welcome(welcome, invited_user, user_id))

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=GroupTypes.MessageEvent)
async def handlers(message: GroupTypes.MessageEvent):
    payload = message.object.payload or {}
    command = str(payload.get("command")).lower()
    user_id = message.object.user_id
    chat_id = payload.get("chatId")

    # These callbacks are available in private messages and do not require a chat.
    if command == "bot_activity":
        await edit_callback_message(message, bot_uptime_text(), private_menu_keyboard())
        return True
    if command == "server_info":
        await edit_callback_message(
            message,
            f"Информация о сервере\n\n{settings.info_text}",
            private_menu_keyboard(),
        )
        return True
    if command == "private_profile":
        await edit_callback_message(
            message, await private_profile_text(user_id), private_menu_keyboard()
        )
        return True
    if command == "private_chats":
        await edit_callback_message(
            message, await private_chats_text(user_id), private_menu_keyboard()
        )
        return True
    if command == "private_commands":
        await edit_callback_message(
            message, await private_commands_text(user_id), private_menu_keyboard()
        )
        return True
    if command == "private_developer":
        await edit_callback_message(
            message,
            "TAHSHKENT HELPER — бот для управления и модерации бесед ВКонтакте.\n\n"
        "Он помогает управлять ролями, предупреждениями, блокировками, "
        "никами, антифлудом и связанными беседами сервера.\n\n"
        "Разработчик: @qq_joseph (qq_joseph)\n\n"
        "Выберите нужный раздел с помощью кнопок ниже.",
            private_menu_keyboard(),
        )
        return True
    if command == "setup_type":
        if not chat_id or not await check_chat(chat_id):
            return True
        if not await can_manage_chat_setup(user_id, chat_id):
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"}),
            )
            return True
        chat_type = str(payload.get("type", "")).lower()
        if chat_type not in CHAT_TYPES:
            return True
        await set_chat_type(chat_id, chat_type)
        server_id, is_synced = await get_chat_activation_state(chat_id)
        keyboard = sync_chat_keyboard(chat_id) if server_id and not is_synced else None
        await edit_callback_message(
            message,
            f'Установлен тип беседы: {CHAT_TYPES[chat_type]["title"]}.\n\n'
            + ('Теперь привяжите беседу: /server "ID".' if not server_id else 'Теперь выполните /sync.'),
            keyboard,
        )
        return True
    if command == "setup_sync":
        if not chat_id or not await check_chat(chat_id):
            return True
        if not await can_manage_chat_setup(user_id, chat_id):
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"}),
            )
            return True
        server_id, _ = await get_chat_activation_state(chat_id)
        if not server_id:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Сначала выполните /server <ID>."}),
            )
            return True
        await sync_server_data(chat_id)
        await mark_chat_synced(chat_id, True)
        await edit_callback_message(message, "Синхронизация выполнена успешно.")
        return True

    if chat_id and (not await check_chat(chat_id) or not await is_chat_ready(chat_id)):
        return True
    if command == "nicksminus":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True
        page = payload.get("page")
        if page < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Это первая страница!"})
            )
            return True

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nicksMinus", "page": page - 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("Без ников", {"command": "nonicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nicksPlus", "page": page - 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )
        nicks_str = '\n'.join(await nlist(chat_id, page-1))
        await edit_callback_message(message, f"Пользователи с ником [{page-1} страница]:\n{nicks_str}\n\nПользователи без ников: «/nonick»", keyboard)

    if command == "nicksplus":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        page = payload.get("page")

        nicks = await nlist(chat_id, page + 1)
        if len(nicks) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Это последняя страница!"})
            )
            return True

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nicksMinus", "page": page+1, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("Без ников", {"command": "nonicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nicksPlus", "page": page+1, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )
        nicks_str = '\n'.join(nicks)
        await edit_callback_message(message, f"Пользователи с ником [{page + 1} страница]:\n{nicks_str}\n\nПользователи без ников: «/nonick»", keyboard)

    if command == "nonicks":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        nonicks = await nonick(chat_id, 1)
        nonick_list = '\n'.join(nonicks)
        if nonick_list == "": nonick_list = "Пользователи без ников отсутствуют!"

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nonickMinus", "page": 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("С никами", {"command": "nicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nonickPlus", "page": 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )

        await edit_callback_message(message, f"Пользователи без ников [1]:\n{nonick_list}\n\nПользователи с никами: «/nlist»", keyboard)

    if command == "nicks":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        nicks = await nlist(chat_id, 1)
        nick_list = '\n'.join(nicks)
        if nick_list == "": nick_list = "Ники отсутствуют!"

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nicksMinus", "page": 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("Без ников", {"command": "nonicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nicksPlus", "page": 1, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )

        await edit_callback_message(message, f"Пользователи с ником [1 страница]:\n{nick_list}\n\nПользователи без ников: «/nonick»", keyboard)

    if command == "nonickminus":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        page = payload.get("page")
        if page < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Это первая страница!"})
            )
            return True

        target_page = page - 1
        nonicks = await nonick(chat_id, target_page)
        nonick_list = '\n'.join(nonicks)
        if nonick_list == "": nonick_list = "Пользователи без ников отсутствуют!"

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nonickMinus", "page": target_page, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("С никами", {"command": "nicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nonickPlus", "page": target_page, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )

        await edit_callback_message(message, f"Пользователи без ников [{target_page}]:\n{nonick_list}\n\nПользователи с никами: «/nlist»", keyboard)

    if command == "nonickplus":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True
        page = payload.get("page")
        target_page = page + 1
        nonicks = await nonick(chat_id, target_page)
        if len(nonicks) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Это последняя страница!"})
            )
            return True

        nonicks_str = '\n'.join(nonicks)
        keyboard = (
            Keyboard(inline=True)
            .add(Callback("⏪", {"command": "nonickMinus", "page": target_page, "chatId": chat_id}),
                 color=KeyboardButtonColor.NEGATIVE)
            .add(Callback("С никами", {"command": "nicks", "chatId": chat_id}), color=KeyboardButtonColor.PRIMARY)
            .add(Callback("⏩", {"command": "nonickPlus", "page": target_page, "chatId": chat_id}),
                 color=KeyboardButtonColor.POSITIVE)
        )
        await edit_callback_message(message, f"Пользователи без ников [{target_page}]:\n{nonicks_str}\n\nПользователи с никами: «/nlist»", keyboard)

    if command == "clear":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        await clear(user, chat_id, message.group_id, 2000000000+chat_id)
        await edit_callback_message(message, f"@id{user_id} ({await get_user_name(user_id, chat_id)}) очистил(-а) сообщения @id{user} ({await get_user_name(user, chat_id)})")

    if command == "unwarn":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        if await equals_roles(user_id, user, chat_id) < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Вы не можете снять пред данному пользователю!"})
            )
            return True

        await unwarn(chat_id, user)
        await edit_callback_message(message, f"@id{user_id} ({await get_user_name(user_id, chat_id)}) снял(-а) предупреждение @id{user} ({await get_user_name(user, chat_id)})")

    if command == 'stats':
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        stats = await user_statistics(user, chat_id)
        await edit_callback_message(message, format_user_statistics(stats))

    if command == "activewarns":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        warns = await gwarn(user, chat_id)
        string_info = str
        if not warns: string_info = "Активных предупреждений нет!"
        else: string_info = f"@id{warns['moder']} ({await get_user_name(warns['moder'], chat_id)}) | {warns['reason']} | {warns['count']}/3 | {warns['time']}"

        keyboard = (
            Keyboard(inline=True)
            .add(Callback("История предупреждений", {"command": "warnhistory", "user": user, "chatId": chat_id}),
                 color=KeyboardButtonColor.PRIMARY)
        )

        await edit_callback_message(message, f"Активные предупреждения @id{user} ({await get_user_name(user, chat_id)}):\n{string_info}", keyboard)

    if command == "warnhistory":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")

        warnhistory_mass = await warnhistory(user, chat_id)
        if not warnhistory_mass:wh_string = "Предупреждений не было!"
        else:wh_string = '\n'.join(warnhistory_mass)

        await edit_callback_message(message, f"Информация о всех предупреждениях @id{user} ({await get_user_name(user, chat_id)})\nКоличество предупреждений: {await get_warns(user, chat_id)}\n\nПоследние предупреждения:\n{wh_string}")

    if command == "unmute":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")

        if await get_role(user_id, chat_id) <= await get_role(user, chat_id):
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        await unmute(user, chat_id)
        await edit_callback_message(message, f"@id{user_id} ({await get_user_name(user_id, chat_id)}) размутил(-а) @id{user} ({await get_user_name(user, chat_id)})")

    if command == "unban":
        if await get_role(user_id, chat_id) < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        if await equals_roles(user_id, user, chat_id) < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps(
                    {"type": "show_snackbar", "text": "Вы не можете снять бан данному пользователю!"})
            )
            return True

        await unban(user, chat_id)
        await edit_callback_message(message, f"@id{user_id} ({await get_user_name(user_id, chat_id)}) разблокировал(-а) @id{user} ({await get_user_name(user, chat_id)})")

    if command == "kick":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user = payload.get("user")
        if await equals_roles(user_id, user, chat_id) < 2:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps(
                    {"type": "show_snackbar", "text": "Вы не можете кикнуть данного пользователя!"})
            )
            return True

        try: await bot.api.messages.remove_chat_user(chat_id, user)
        except: pass

        await edit_callback_message(message, f"@id{user_id} ({await get_user_name(user_id, chat_id)}) кикнул(-а) @id{user} ({await get_user_name(user, chat_id)})")

    if command == "alt":
        if await get_role(user_id, chat_id) < 1:
            await bot.api.messages.send_message_event_answer(
                event_id=message.object.event_id,
                peer_id=message.object.peer_id,
                user_id=message.object.user_id,
                event_data=json.dumps({"type": "show_snackbar", "text": "Недостаточно прав!"})
            )
            return True

        user_role = await get_role(user_id, chat_id)
        await edit_callback_message(message, alternative_commands_text(user_role))
