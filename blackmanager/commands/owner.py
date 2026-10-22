"""Owner commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['antiflood', 'af', 'welcome', 'welcometext', 'wtext', 'invite', 'leave', 'addzamadmin', 'zamadmin', 'addzamadm', 'zadm', 'pull', 'setpull', 'server', 'сервер', 'type', 'тип', 'editowner', 'owner', 'setowner'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['antiflood', 'af']:
        if await get_role(user_id, chat_id) < 6:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if await get_antiflood(chat_id):
            await set_antiflood(chat_id, 0)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выключил(-а) режим антифлуда', disable_mentions=1)
        else:
            await set_antiflood(chat_id, 1)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) включил(-а) режим антифлуда', disable_mentions=1)
    if command in ['welcome', 'welcometext', 'wtext']:
        if await get_role(user_id, chat_id) < 3:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if len(arguments) < 2:
            await message.reply(f'Укажите текст приветсвия, либо напишите «off»\n\nАктивный текст: {await get_welcome(chat_id)}\n\n«%u» - заменяется на @id пользователя\n«%n» - заменяется на тег с именем пользователя\n«%i» - заменяется на @id пригласившего\n«%p» - заменяется на тег с именем пригласившего')
            return True
        text = await get_string(arguments, 1)
        await set_welcome(chat_id, text)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) изменил(-а) приветствие в беседе')
    if command in ['invite']:
        if await get_role(user_id, chat_id) < 6:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        result = await invite_kick(chat_id, True)
        if result:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) включил(-а) функцию приглашения модераторами')
        else:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выключил(-а) функцию приглашения модераторами')
    if command in ['leave']:
        if await get_role(user_id, chat_id) < 6:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        result = await leave_kick(chat_id, True)
        if result:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) включил(-а) функцию исключения при выходе')
        else:
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выключил(-а) функцию исключения при выходе')
    if command in ['addzamadmin', 'zamadmin', 'addzamadm', 'zadm']:
        if await get_role(user_id, chat_id) < 6:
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
        await roleG(user, chat_id, 5)
        await message.answer(f'{await user_mention(user_id)} выдал(-а) права заместителя главного администратора {await user_mention(user)}.', disable_mentions=1)
    if command in ['pull', 'setpull', 'server', 'сервер']:
        if not await can_manage_chat_setup(user_id, chat_id):
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if len(arguments) < 2:
            await message.reply('Укажите ID сетки бесед. 0 - удалить привязку')
            return True
        setka = arguments[1]
        try:
            setka = int(setka)
        except:
            await message.reply('ID сетки должно быть в виде чила')
            return True
        if setka < 0:
            await message.reply('ID сетки не должен быть меньше нуля')
            return True
        if setka > 2000:
            await message.reply('ID сетки не должен быть больше 2000')
            return True
        await set_pull(chat_id, setka)
        if setka == 0:
            await message.answer('Вы отвязали беседу от сервера.', disable_mentions=1)
        else:
            await message.answer(
                f'Беседа привязана к серверу «{setka}».\n\nТеперь выполните /sync.',
                disable_mentions=1,
                keyboard=sync_chat_keyboard(chat_id),
            )
    if command in ['type', 'тип']:
        if not await can_manage_chat_setup(user_id, chat_id):
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if len(arguments) < 2:
            current = await get_chat_type(chat_id)
            await message.reply(
                f'Текущий тип беседы: {current}. Доступные типы: adm, leader, helper, game.',
                disable_mentions=1,
                keyboard=chat_type_keyboard(chat_id),
            )
            return True
        chat_type = arguments_lower[1]
        if chat_type not in CHAT_TYPES:
            await message.reply(
                'Неизвестный тип. Доступные типы: adm, leader, helper, game.',
                disable_mentions=1,
            )
            return True
        await set_chat_type(chat_id, chat_type)
        await message.answer(f'Установлен тип беседы: {CHAT_TYPES[chat_type]["title"]}.', disable_mentions=1)
    if command in ['editowner', 'owner', 'setowner']:
        if await get_role(user_id, chat_id) < 6:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if user == user_id:
            return await message.reply('Вы не можете передать права самому себе!')
        if len(arguments) <= 2:
            return await message.reply('После ссылки на пользователя напишите <<confirm>> (Пример: /owner @id1 confirm)')
        if not arguments_lower[2] == 'confirm':
            return await message.reply('После ссылки на пользователя напишите <<confirm>> (Пример: /owner @id1 confirm)')
        await set_onwer(user, chat_id)
        await message.answer(f'{await user_mention(user_id)} изменил(-а) владельца служебной привязки беседы на {await user_mention(user)}. Роли пользователей не изменены.')
