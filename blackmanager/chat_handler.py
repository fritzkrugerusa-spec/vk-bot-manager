"""Top-level chat message parsing, checks, and command dispatch."""

import logging

from .commands.context import CommandContext
from .commands.dispatcher import dispatch
from .core import *  # noqa: F403

LOGGER = logging.getLogger(__name__)


@bot.on.chat_message()
async def on_chat_message(message: Message):
    bot_identifiers = ['!', '+', '/']
    user_id = message.from_id
    chat_id = message.chat_id
    peer_id = message.peer_id
    arguments = message.text.split(' ')
    arguments_lower = message.text.lower().split(' ')
    try:
        command_identifier = arguments[0].strip()[0]
        command = arguments_lower[0][1:]
    except:
        command_identifier = ' '
        command = ' '

    if command_identifier in bot_identifiers:
        if command not in ['start', 'старт', 'активировать'] and not await check_chat(chat_id):
            return True
        if not await ensure_bot_chat_access(chat_id, message.peer_id):
            await message.reply('Бот не будет работать без звезды в беседе!', disable_mentions=1)
            return True

        if command in ['start', 'старт', 'активировать']:
            if await check_chat(chat_id):
                server_id, is_synced = await get_chat_activation_state(chat_id)
                if not server_id:
                    await message.reply(
                        'Бот уже активирован.\n'
                        'Выберите тип беседы и выполните /server <ID>.',
                        disable_mentions=1,
                        keyboard=chat_type_keyboard(chat_id),
                    )
                elif not is_synced:
                    await message.reply(
                        'Бот уже активирован. Завершите настройку командой /sync.',
                        disable_mentions=1,
                        keyboard=sync_chat_keyboard(chat_id),
                    )
                else:
                    await message.reply('Бот уже активирован.', disable_mentions=1)
                return True
            try:
                conversation = await bot.api.messages.get_conversations_by_id(
                    peer_ids=peer_id,
                    extended=1,
                    fields='chat_settings',
                    group_id=message.group_id,
                )
                items = json.loads(conversation.json()).get('items', [])
                owner = int(items[0]['chat_settings']['owner_id'])
                chat_title = items[0]['chat_settings'].get('title', 'Беседа')
            except (IndexError, KeyError, TypeError, ValueError):
                await message.reply(
                    'Не удалось получить настройки беседы. Выдайте боту права администратора.',
                    disable_mentions=1,
                )
                return True
            if owner != user_id and not await is_global_manager(user_id):
                await message.reply(
                    'Активировать бота может только создатель беседы или менеджер бота.',
                    disable_mentions=1,
                )
                return True
            await new_chat(chat_id, peer_id, owner)
            await set_chat_title(chat_id, chat_title)
            await message.reply(
                'Бот успешно активирован.\n\n'
                'Выберите тип беседы и привяжите её командой /server <ID>.\n'
                'После привязки выполните /sync.',
                disable_mentions=1,
                keyboard=chat_type_keyboard(chat_id),
            )
            return True

        if not await check_chat(chat_id):
            return True

        server_id, is_synced = await get_chat_activation_state(chat_id)
        setup_commands = {
            'server', 'setpull', 'pull', 'сервер',
            'type', 'тип',
            'sync', 's', 'синхронизация', 'синхронизировать',
        }
        if (server_id == 0 or not is_synced) and command not in setup_commands:
            return True

        if command in ['sync', 's', 'синхронизация', 'синхронизировать']:
            if not await can_manage_chat_setup(user_id, chat_id):
                await message.reply('Недостаточно прав!', disable_mentions=1)
                return True
            if server_id == 0:
                await message.reply('Сначала привяжите беседу: /server <ID>.', disable_mentions=1)
                return True
            await sync_server_data(chat_id)
            await mark_chat_synced(chat_id, True)
            await message.reply('Синхронизация выполнена успешно.', disable_mentions=1)
            return True

        if is_synced:
            if await get_mute(user_id, chat_id):
                try:
                    await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                except:
                    pass
                return True
            elif await check_quit(chat_id) and await get_role(user_id, chat_id) < await get_silence_min_role(chat_id):
                try:
                    await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                except:
                    pass
                return True
            elif await get_filter(chat_id):
                for i in await get_banwords(chat_id):
                    if i in message.text.lower() and await get_role(user_id, chat_id) < 1:
                        await mute(user_id, chat_id, 'Бот', 'Написание запрещенных слов', 30)
                        keyboard = Keyboard(inline=True).add(Callback('Снять мут', {'command': 'unmute', 'chatId': chat_id, 'user': user_id}), color=KeyboardButtonColor.POSITIVE)
                        await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) получил(-а) мут на 30 минут за написание запрещенного слова!')
                        try:
                            await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                        except:
                            pass
                        return True
        if command in ['id', 'ид', 'getid', 'гетид', 'получитьид', 'giveid']:
            user = int
            if message.reply_message:
                user = message.reply_message.from_id
            elif len(arguments) >= 2 and await getID(arguments[1]):
                user = await getID(arguments[1])
            else:
                user = user_id
            if user < 0:
                await message.reply(f'Оригинальная ссылка [club{abs(user)}|сообщества]:\nhttps://vk.com/club{abs(user)}', disable_mentions=1)
                return True
            await message.reply(
                f'Оригинальная ссылка {await user_mention(user)}:\nhttps://vk.com/id{user}',
                disable_mentions=1,
            )
        if message.reply_message and message.reply_message.from_id < 0:
            return True

        context = CommandContext(
            message=message,
            command=command,
            arguments=arguments,
            arguments_lower=arguments_lower,
            user_id=user_id,
            chat_id=chat_id,
            peer_id=peer_id,
        )
        try:
            return await dispatch(context)
        except Exception as error:
            LOGGER.exception("Command /%s failed in chat %s", command, chat_id)
            await message.reply(
                f'Ошибка выполнения /{command}: {type(error).__name__}. '
                'Подробности записаны в лог Render.',
                disable_mentions=1,
            )
            return True
    else:
        if user_id < 1:
            return True
        if await check_chat(chat_id):
            if not await is_chat_ready(chat_id):
                return True
            if await get_mute(user_id, chat_id):
                try:
                    await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                except:
                    pass
                return True
            elif await check_quit(chat_id) and await get_role(user_id, chat_id) < await get_silence_min_role(chat_id):
                try:
                    await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                except:
                    pass
                return True
            elif await get_filter(chat_id):
                bws = await get_banwords(chat_id)
                for i in bws:
                    if i in message.text.lower() and await get_role(user_id, chat_id) < 1:
                        await mute(user_id, chat_id, 'Бот', 'Написание запрещенных слов', 30)
                        keyboard = Keyboard(inline=True).add(Callback('Снять мут', {'command': 'unmute', 'chatId': chat_id, 'user': user_id}), color=KeyboardButtonColor.POSITIVE)
                        await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) получил(-а) мут на 30 минут за написание запрещенного слова!', disable_mentions=1, keyboard=keyboard)
                        try:
                            await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                        except:
                            pass
                        return True
            await new_message(user_id, message.message_id, message.conversation_message_id, chat_id)
            if await get_antiflood(chat_id) and await get_spam(user_id, chat_id) and await get_role(user_id, chat_id) < 1:
                keyboard = Keyboard(inline=True).add(Callback('Снять мут', {'command': 'unmute', 'chatId': chat_id, 'user': user_id}), color=KeyboardButtonColor.POSITIVE)
                await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) получил(-а) мут на 30 минут за спам!', disable_mentions=1, keyboard=keyboard)
                await mute(user_id, chat_id, 'Bot', 'Спам', 30)
                try:
                    await bot.api.messages.delete(group_id=message.group_id, peer_id=message.peer_id, delete_for_all=True, cmids=message.conversation_message_id)
                except:
                    pass
