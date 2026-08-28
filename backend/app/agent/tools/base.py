"""
NexusBrain — Agent Tool Base Classes & Registry.
"""

from __future__ import annotations

from typing import Any, Callable
from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]
    requires_confirmation: bool = True


class ToolRegistry:
    """Central registry of available tools for Gemini 2.0."""

    _tools: dict[str, ToolDefinition] = {}
    _handlers: dict[str, Callable[..., Any]] = {}

    @classmethod
    def register(cls, definition: ToolDefinition, handler: Callable[..., Any]) -> None:
        cls._tools[definition.name] = definition
        cls._handlers[definition.name] = handler

    @classmethod
    def get_all_tools(cls) -> list[ToolDefinition]:
        return list(cls._tools.values())

    @classmethod
    def get_handler(cls, name: str) -> Callable[..., Any] | None:
        return cls._handlers.get(name)
