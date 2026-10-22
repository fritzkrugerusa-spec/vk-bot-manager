"""Commands available to every chat member."""

import logging

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset([
    'stats', 'стата', 'статистика', 'stata', 'statistic',
    'info', 'инфо', 'help', 'помощь', 'хелп', 'команды', 'commands',
])
LOGGER = logging.getLogger(__name__)


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    user_id = context.user_id
    chat_id = context.chat_id

    if command in ['info', 'инфо']:
        await message.reply(settings.info_text, disable_mentions=1)
        return True

    if command in ['stats', 'стата', 'статистика', 'stata', 'statistic']:
        try:
            user = user_id
            if message.reply_message:
                user = message.reply_message.from_id
            elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
                user = message.fwd_messages[0].from_id
            elif len(arguments) >= 2:
                user = await getID(arguments[1]) or user_id
            if user < 0:
                await message.reply('Нельзя взаимодействовать с сообществом!')
                return True
            await message.reply(
                format_user_statistics(await user_statistics(user, chat_id)),
                disable_mentions=1,
            )
        except Exception as error:
            LOGGER.exception("The /stats command failed")
            await message.reply(
                f"Не удалось получить статистику ({type(error).__name__}). "
                "Подробности записаны в лог Render.",
                disable_mentions=1,
            )
        return True

    if command in ['help', 'помощь', 'хелп', 'команды', 'commands']:
        role = await get_role(user_id, chat_id)
        keyboard = None
        if role >= 1:
            keyboard = Keyboard(inline=True).add(
                Callback('Альтернативные команды', {'command': 'alt', 'chatId': chat_id}),
                color=KeyboardButtonColor.PRIMARY,
            )
        await message.reply(
            alternative_commands_text(role), disable_mentions=1, keyboard=keyboard
        )
        return True
