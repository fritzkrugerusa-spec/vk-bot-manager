"""Administrator commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['quiet', 'silence', 'тишина', 'skick', 'снят', 'скик', 'sban', 'сбан', 'sunban', 'санбан', 'сунбан', 'addspecadm', 'specadm', 'addzamkur', 'zamkur', 'rnickall', 'allrnick', 'arnick', 'mrnick', 'ssetnick', 'ssnick', 'ссетник', 'sremovenick', 'srnick', 'szov', 'serverzov', 'сзов', 'srole', 'prole', 'pullrole'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['quiet', 'silence', 'тишина']:
        if await get_role(user_id, chat_id) < 3:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        silence = await quiet(chat_id)
        if silence:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) включил(-а) режим тишины!')
        else:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выключил(-а) режим тишины!')
    if command in ['skick', 'снят', 'скик']:
        if await get_role(user_id, chat_id) < 4:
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
            await message.reply('Вы не можете исключить данного пользователя!', disable_mentions=1)
            return True
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала укажите сетку бесед, используя /pull <число>')
            return True
        reason = await get_string(arguments, arg)
        for i in pull:
            try:
                await bot.api.messages.remove_chat_user(i, user)
                if reason:
                    await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед\nПричина: {reason}', disable_mentions=1, random_id=0)
                else:
                    await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед', disable_mentions=1, random_id=0)
            except:
                if i == chat_id:
                    try:
                        if reason:
                            await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед\nПричина: {reason}', disable_mentions=1, random_id=0)
                        else:
                            await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед', disable_mentions=1, random_id=0)
                    except:
                        pass
        if not chat_id in pull:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав {await user_mention(user_id)} был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['addzamkur', 'zamkur']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = message.reply_message.from_id if message.reply_message else None
        if user is None and len(arguments) >= 2:
            user = await getID(arguments[1])
        if not user:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать роль данному пользователю!', disable_mentions=1)
            return True
        await roleG(user, chat_id, 3)
        await message.answer(
            f'{await user_mention(user_id)} выдал(-а) права заместителя куратора '
            f'{await user_mention(user)}.',
            disable_mentions=1,
        )
    if command in ['sban', 'сбан']:
        if await get_role(user_id, chat_id) < 5:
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
            await message.reply('Вы не можете заблокировать данного пользователя!', disable_mentions=1)
            return True
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала укажите сетку бесед, используя /pull <число>')
            return True
        reason = await get_string(arguments, arg)
        if not reason:
            await message.reply('Укажите причину блокировки!')
            return True
        await server_ban(user, user_id, chat_id, reason)
        for i in pull:
            try:
                await ban(user, user_id, i, reason)
                await bot.api.messages.remove_chat_user(i, user)
                keyboard = Keyboard(inline=True).add(Callback('Снять бан', {'command': 'unban', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE)
                await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) заблокировал(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед\nПричина: {reason}', disable_mentions=1, random_id=0, keyboard=keyboard)
            except:
                if i == chat_id:
                    try:
                        if reason:
                            await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) заблокировал(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед\nПричина: {reason}', disable_mentions=1, random_id=0)
                        else:
                            await bot.api.messages.send(peer_id=2000000000 + i, message=f'@id{user_id} ({await get_user_name(user_id, chat_id)}) заблокировал(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед', disable_mentions=1, random_id=0)
                    except:
                        pass
        if not chat_id in pull:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) заблокировал(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед\nПричина: {reason}', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав {await user_mention(user_id)} был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['sunban', 'санбан', 'сунбан']:
        if await get_role(user_id, chat_id) < 5:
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
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала укажите сетку бесед, используя /pull <число>')
            return True
        await server_unban(user, chat_id)
        for i in pull:
            try:
                await unban(user, i)
            except:
                pass
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) разблокировал(-а) @id{user} ({await get_user_name(user, chat_id)}) в сетке бесед')
    if command in ['addspecadm', 'specadm']:
        if await get_role(user_id, chat_id) < 3:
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
        await roleG(user, chat_id, 2)
        await message.answer(f'{await user_mention(user_id)} выдал(-а) права следящего администратора {await user_mention(user)}.', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав {await user_mention(user_id)} был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['rnickall', 'allrnick', 'arnick', 'mrnick']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        await rnickall(chat_id)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) очистил(-а) ники в беседе', disable_mentions=1)
    if command in ['ssetnick', 'ssnick', 'ссетник']:
        if await get_role(user_id, chat_id) < 4:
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
            await message.reply('Вы не можете установить ник данному пользователю!', disable_mentions=1)
            return True
        nick = await get_string(arguments, arg)
        if not nick:
            await message.reply('Укажите ник пользователя!', disable_mentions=1)
            return True
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала привяжите беседу к серверу командой /server <ID>.')
            return True
        for linked_chat in pull:
            await setnick(user, linked_chat, nick)
        await message.answer(
            f'{await user_mention(user_id)} установил(-а) '
            f'ник «{nick}» пользователю {await user_mention(user)} во всех беседах сервера.',
            disable_mentions=1,
        )
    if command in ['sremovenick', 'srnick']:
        if await get_role(user_id, chat_id) < 4:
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
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала укажите сетку бесед, используя /pull <число>')
            return True
        for i in pull:
            try:
                await rnick(user, i)
            except:
                pass
        await message.answer(f'{await user_mention(user_id)} убрал(-а) ник {await user_mention(user)} в сетке бесед', disable_mentions=1)
    if command in ['szov', 'serverzov', 'сзов']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        reason = await get_string(arguments, 1)
        if not reason:
            await message.reply('Укажите причину вызова!')
            return True
        if not await get_pull_chats(chat_id):
            return await message.reply('Сначала укажите сетку бесед!')
        for i in await get_pull_chats(chat_id):
            users = await bot.api.messages.get_conversation_members(peer_id=2000000000 + i, fields=['online_info', 'online'])
            users = json.loads(users.json())
            await cache_vk_profiles(users.get('profiles', []))
            user_f = []
            gi = 0
            for b in users['profiles']:
                if not b['id'] == user_id:
                    gi = gi + 1
                    if gi <= 100:
                        user_f.append(f"@id{b['id']} (🖤)")
            zov_users = ''.join(user_f)
            await bot.api.messages.send(peer_id=2000000000 + i, message=f'🔔 Вы были вызваны администратором беседы\n\n{zov_users}\n\n❗ Причина вызова: {reason}', random_id=0)
    if command in ['srole', 'prole', 'pullrole']:
        if await get_role(user_id, chat_id) < 5:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        arg = 2
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 1
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await get_role(user_id, chat_id) <= await get_role(user, chat_id):
            return await message.reply('Вы не можете взаимодействовать с данным пользователем!')
        if len(arguments) < arg + 1:
            return await message.reply('Укажите аргументы!')
        if not arguments[arg].isdigit():
            return await message.reply('Укажите число!')
        level = int(arguments[arg])
        if level >= await get_role(user_id, chat_id):
            return await message.reply('Вы не можете выдать роль, которая выше вашей!')
        if level < 0:
            return await message.reply('Нельзя выдать такую роль!')
        if await get_pull_id(chat_id) == 0:
            return await message.reply('Сначала укажите сетку бесед, используя /pull')
        chats = await get_pull_chats(chat_id)
        for i in chats:
            await roleG(user, i, level)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выдал(-а) уровень прав {level} в сетке бесед пользователю @id{user} ({await get_user_name(user, chat_id)})')
