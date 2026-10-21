"""Shared parsed message context passed to command modules."""

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class CommandContext:
    message: Any
    command: str
    arguments: list[str]
    arguments_lower: list[str]
    user_id: int
    chat_id: int
    peer_id: int
