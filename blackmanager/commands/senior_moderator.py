"""Senior Moderator commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['ban', 'бан', 'блокировка', 'unban', 'унбан', 'снятьбан', 'addmoder', 'moder', 'removerole', 'rrole', 'снятьроль', 'zov', 'зов', 'вызов', 'ozov', 'online', 'озов', 'onlinelist', 'olist', 'олист', 'banlist', 'bans', 'банлист', 'баны', 'inactivelist', 'inactive', 'ilist', 'mkick', 'мкик', 'masskick'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['ban', 'бан', 'блокировка']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        arg = 0
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 1
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
            arg = 1
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
            arg = 2
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать бан данному пользователю!', disable_mentions=1)
            return True
        reason = await get_string(arguments, arg)
        if not reason:
            await message.reply('Укажите причину бана!')
            return True
        if await checkban(user, chat_id):
            await message.reply('Пользователь уже заблокирован в этой беседе!')
            return True
        await ban(user, user_id, chat_id, reason)
        try:
            await bot.api.messages.remove_chat_user(chat_id, user)
        except:
            pass
        keyboard = Keyboard(inline=True).add(Callback('Снять бан', {'command': 'unban', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) заблокировал(-а) @id{user} ({await get_user_name(user, chat_id)})\nПричина: {reason}', disable_mentions=1, keyboard=keyboard)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['unban', 'унбан', 'снятьбан']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        getban = await checkban(user, chat_id)
        if not getban:
            await message.reply('Пользователь не заблокирован в этой беседе')
            return True
        if await equals_roles(user_id, getban['moder'], chat_id) < 1:
            await message.reply('Вы не можете снять бан данному пользователю, т.к. его заблокировал человек с уровнем прав выше!', disable_mentions=1)
            return True
        await unban(user, chat_id)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) разблокировал(-а) @id{user} ({await get_user_name(user, chat_id)})', disable_mentions=1)
    if command in ['addmoder', 'moder']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать роль данному пользователю!', disable_mentions=1)
            return True
        await roleG(user, chat_id, 1)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выдал(-а) права модератора @id{user} ({await get_user_name(user, chat_id)})', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['removerole', 'rrole', 'снятьроль']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать роль данному пользователю!', disable_mentions=1)
            return True
        await roleG(user, chat_id, 0)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) забрал(-а) роль у @id{user} ({await get_user_name(user, chat_id)})', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['zov', 'зов', 'вызов']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        reason = await get_string(arguments, 1)
        if not reason:
            await message.reply('Укажите причину вызова!')
            return True
        users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online_info', 'online'])
        users = json.loads(users.json())
        user_f = []
        gi = 0
        for i in users['profiles']:
            if not i['id'] == user_id:
                gi = gi + 1
                if gi <= 100:
                    user_f.append(f"@id{i['id']} (🖤)")
        zov_users = ''.join(user_f)
        await message.answer(f'🔔 Вы были вызваны @id{user_id} (администратором) беседы\n\n{zov_users}\n\n❗ Причина вызова: {reason}')
    if command in ['ozov', 'online', 'озов']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        reason = await get_string(arguments, 1)
        if not reason:
            await message.reply('Укажите причину вызова!')
            return True
        users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online_info', 'online'])
        users = json.loads(users.json())
        online_users = []
        gi = 0
        for i in users['profiles']:
            if i['online'] == 1:
                if not i['id'] == user_id:
                    gi = gi + 1
                    if gi <= 100:
                        online_users.append(f"@id{i['id']} (♦️)")
        online_zov = ''.join(online_users)
        await message.answer(f'🔔 Вы были вызваны @id{user_id} (администратором) беседы\n\n{online_zov}\n\n❗ Причина вызова: {reason}')
    if command in ['onlinelist', 'olist', 'олист']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online', 'online_info'])
        users = json.loads(users.json())
        online_users = []
        gi = 0
        for i in users['profiles']:
            if i['online'] == 1:
                if not i['id'] == user_id:
                    gi = gi + 1
                    if gi <= 80:
                        if i['online_info']['is_mobile'] == False:
                            online_users.append(f"@id{i['id']} ({await get_user_name(i['id'], chat_id)}) -- 💻")
                        else:
                            online_users.append(f"@id{i['id']} ({await get_user_name(i['id'], chat_id)}) -- 📱")
        olist_users = '\n'.join(online_users)
        await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}), cписок пользователей онлайн\n\n{olist_users}\n\nВсего в онлайн: {gi}', disable_mentions=1)
    if command in ['banlist', 'bans', 'банлист', 'баны']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        bans = await banlist(chat_id)
        bans_do = []
        gi = 0
        for i in bans:
            gi = gi + 1
            if gi <= 10:
                bans_do.append(i)
        bans_str = '\n'.join(bans_do)
        await message.reply(f'Информация о последних 10 блокировках в беседе:\n\n{bans_str}\n\nВсего блокировок: {gi}', disable_mentions=1)
    if command in ['inactivelist', 'inactive', 'ilist']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online_info', 'online', 'last_seen'])
        users = json.loads(users.json())
        unactive_users_day = []
        count_uad = 0
        unactive_users_moon = []
        count_uam = 0
        for i in users['profiles']:
            try:
                import time
                currency_time = time.time()
                time_seen = i['last_seen']['time']
                last_seen_device_list = {1: '📱', 2: '📱', 3: '📱', 4: '📱', 5: '📱', 6: '💻', 7: '💻'}
                last_seen_device = last_seen_device_list.get(i['last_seen']['platform'])
                if time_seen <= currency_time - 604800:
                    count_uam = count_uam + 1
                    if count_uam <= 30:
                        info = await bot.api.users.get(i['id'])
                        unactive_users_moon.append(f"{count_uam}) @id{i['id']} ({info[0].first_name} {info[0].last_name}) -- {last_seen_device}")
                elif time_seen <= currency_time - 86400:
                    count_uad = count_uad + 1
                    if count_uad <= 30:
                        info = await bot.api.users.get(i['id'])
                        unactive_users_day.append(f"{count_uad}) @id{i['id']} ({info[0].first_name} {info[0].last_name}) -- {last_seen_device}")
            except:
                pass
        uad = '\n'.join(unactive_users_day)
        uam = '\n'.join(unactive_users_moon)
        await message.reply(f'Список неактивных пользователей [Более недели]\n{uam}\n\nБолее дня\x08{uad}', disable_mentions=1)
    if command in ['mkick', 'мкик', 'masskick']:
        if await get_role(user_id, chat_id) < 2:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if len(arguments) <= 1:
            await message.reply('Укажите пользователя(-ей)', disable_mentions=1)
            return True
        if len(arguments) >= 30:
            await message.reply('Не более 30 пользователей!', disable_mentions=1)
            return True
        if arguments[1] in ['all', 'все']:
            if await get_role(user_id, chat_id) < 5:
                await message.reply('Недостаточно прав!', disable_mentions=1)
                return True
            users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online_info', 'online'])
            users = json.loads(users.json())
            user_f = []
            gi = 0
            for i in users['profiles']:
                if not i['id'] == user_id and await get_role(i['id'], chat_id) <= 0:
                    await bot.api.messages.remove_chat_user(chat_id, int(i['id']))
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) пользователей без ролей', disable_mentions=1)
            return True
        do_users = []
        for i in range(len(arguments)):
            if i <= 0:
                pass
            else:
                do_users.append(arguments[i])
        users = []
        for i in do_users:
            idp = await getID(i)
            if idp:
                users.append(idp)
        kick_users_list = []
        for i in users:
            if await equals_roles(user_id, i, chat_id) < 2:
                await message.answer(f'У @id{i} уровень прав выше!', disable_mentions=1)
            else:
                try:
                    await bot.api.messages.remove_chat_user(chat_id, i)
                    info = await bot.api.users.get(int(i))
                    kick_users_list.append(f'@id{i} ({info[0].first_name})')
                except:
                    pass
        kick_users = ', '.join(kick_users_list)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил пользователей: {kick_users}', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
