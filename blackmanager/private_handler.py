"""Private-message menu and onboarding."""

import json

from vkbottle.bot import Message

from .core import (
    bot,
    bot_uptime_text,
    private_chats_text,
    private_commands_text,
    private_menu_keyboard,
    private_profile_text,
    private_welcome_text,
    settings,
)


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

    if text in {"мой профиль", "профиль", "/profile", "/stats"}:
        response = await private_profile_text(message.from_id)
    elif text in {"мои беседы", "беседы", "/chats"}:
        response = await private_chats_text(message.from_id)
    elif text in {"доступные команды", "команды", "/help"}:
        response = await private_commands_text(message.from_id)
    elif text in {"активность бота", "активность", "/activity"}:
        response = bot_uptime_text()
    elif text in {"информация о сервере", "сервер", "/info"}:
        response = f"Информация о сервере\n\n{settings.info_text}"
    elif text in {"разработчик", "/developer"}:
        response =         "TAHSHKENT HELPER — бот для управления и модерации бесед ВКонтакте.\n\n"
        "Он помогает управлять ролями, предупреждениями, блокировками, "
        "никами, антифлудом и связанными беседами сервера.\n\n"
        "Разработчик: @qq_joseph (qq_joseph)\n\n"
        "Выберите нужный раздел с помощью кнопок ниже."
    else:
        response = "Откройте меню бота кнопкой «Начать» или отправьте слово «Начать»."

    await message.answer(
        response,
        keyboard=private_menu_keyboard(),
        disable_mentions=1,
    )
    return True
