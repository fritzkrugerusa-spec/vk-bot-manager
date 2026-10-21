"""Manager commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['news'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['news']:
        if await get_role(user_id, chat_id) < 6:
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
