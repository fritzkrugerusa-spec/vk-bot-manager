"""Private-message menu and onboarding."""

import json

from vkbottle.bot import Message

from .core import bot, private_menu_keyboard, private_welcome_text


def _payload_command(message: Message) -> str:
    payload = getattr(message, "payload", None)
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except (TypeError, ValueError):
            payload = None
    if isinstance(payload, dict):
        return str(payload.get("command", "")).lower()
    return ""


@bot.on.private_message()
async def on_private_message(message: Message):
    text = (message.text or "").strip().lower()
    command = _payload_command(message)
    if text in {"начать", "start", "/start", "меню", "/menu"} or command in {
        "start", "private_menu"
    }:
        await message.answer(
            private_welcome_text(),
            keyboard=private_menu_keyboard(),
            disable_mentions=1,
        )
        return True

    await message.answer(
        "Откройте меню бота кнопкой «Начать» или отправьте слово «Начать».",
        keyboard=private_menu_keyboard(),
        disable_mentions=1,
    )
    return True
