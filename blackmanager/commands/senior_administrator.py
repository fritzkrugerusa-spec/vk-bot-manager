"""Senior Administrator commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['addadmin', 'admin', 'pullinfo', 'pulli', 'demote', 'banwords', 'bws', 'банворды', 'filter', 'sremoverole', 'srrole'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['addadmin', 'admin']:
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
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать роль данному пользователю!', disable_mentions=1)
            return True
        await roleG(user, chat_id, 3)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выдал(-а) права администратора @id{user} ({await get_user_name(user, chat_id)})', disable_mentions=1)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['pullinfo', 'pulli']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        pull = await get_pull_chats(chat_id)
        if not pull:
            pull_str = 'Беседа не находится в связке!'
        else:
            pull_str = f'ID сетки бесед: {await get_pull_id(chat_id)} | Всего бесед в сетке: {len(pull)}'
        await message.reply(f'Информация о сетке бесед\n{pull_str}')
    if command in ['demote']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        users = await bot.api.messages.get_conversation_members(peer_id=message.peer_id, fields=['online_info', 'online'])
        users = json.loads(users.json())
        for i in users['profiles']:
            if not i['id'] == user_id and await get_role(i['id'], chat_id) < 1:
                try:
                    await bot.api.messages.remove_chat_user(chat_id, i['id'])
                except:
                    pass
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) исключил(-а) всех участников без ролей!', disable_mentions=1)
    if command in ['banwords', 'bws', 'банворды']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if len(arguments) < 2:
            bwss = await get_banwords(chat_id)
            bwss_str = ', '.join(bwss)
            await message.reply(f'Список запрещенных слов в беседе\n{bwss_str}\n\nУдалить слово: «/{command} delete <слово>»\nДобавить слово: «/{command} <слово>»')
        elif arguments_lower[1] in ['удалить', 'clear', 'delete'] and len(arguments) > 2:
            slovo = arguments_lower[2]
            await banwords(slovo, True, chat_id)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) удалил(-а) слово из списка запрещенных')
        else:
            slovo = arguments_lower[1]
            await banwords(slovo, False, chat_id)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) добавил(-а) слово в список запрещенных')
    if command in ['filter']:
        if await get_role(user_id, chat_id) < 4:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if await get_filter(chat_id):
            await set_filter(chat_id, 0)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выключил(-а) фильтр запрещенных слов', disable_mentions=1)
        else:
            await set_filter(chat_id, 1)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) включил(-а) фильтр запрещенных слов', disable_mentions=1)
    if command in ['sremoverole', 'srrole']:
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
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете снять роль данному пользователю!', disable_mentions=1)
            return True
        pull = await get_pull_chats(chat_id)
        if not pull:
            await message.reply('Сначала укажите сетку бесед, используя /pull <число>')
            return True
        for i in pull:
            try:
                await roleG(user, i, 0)
            except:
                pass
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) забрал(-а) роль у @id{user} (пользователя) в сетке бесед', disable_mentions=1)
