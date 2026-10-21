"""Route a parsed command to its permission-level module."""

from . import user
from . import moderator
from . import senior_moderator
from . import administrator
from . import senior_administrator
from . import owner
from . import manager
from .context import CommandContext


HANDLERS = (
    (user.COMMANDS, user.handle),
    (moderator.COMMANDS, moderator.handle),
    (senior_moderator.COMMANDS, senior_moderator.handle),
    (administrator.COMMANDS, administrator.handle),
    (senior_administrator.COMMANDS, senior_administrator.handle),
    (owner.COMMANDS, owner.handle),
    (manager.COMMANDS, manager.handle),
)


async def dispatch(context: CommandContext):
    for commands, handler in HANDLERS:
        if context.command in commands:
            return await handler(context)
    return None
