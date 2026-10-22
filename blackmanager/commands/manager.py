"""Manager commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['news', 'addgladmin', 'gladmin', 'addga', 'га'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['news']:
        if not await is_global_manager(user_id):
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        reason = await get_string(arguments, 1)
        if not reason:
            await message.reply('Укажите текст!')
            return True
        peer_ids = await get_all_peerids()
        for i in peer_ids:
            try:
                await bot.api.messages.send(peer_id=i, message=reason, disable_mentions=1, random_id=0)
            except:
                pass
    if command in ['addgladmin', 'gladmin', 'addga', 'га']:
        if not await is_global_manager(user_id):
            await message.reply('Назначить Главного администратора может только менеджер бота!', disable_mentions=1)
            return True
        user = message.reply_message.from_id if message.reply_message else None
        if user is None and len(arguments) >= 2:
            user = await getID(arguments[1])
        if not user:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        await roleG(user, chat_id, 6)
        await message.answer(
            f'{await user_mention(user_id)} выдал(-а) права главного администратора '
            f'{await user_mention(user)}.',
            disable_mentions=1,
        )
