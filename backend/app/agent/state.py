"""
NexusBrain — LangGraph Agent State Definitions.

Defines the typed dictionary and state representation passed across
the agent reasoning graph nodes.
"""

from __future__ import annotations

from typing import Annotated, Any, Sequence
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """LangGraph agent execution state."""

    messages: Annotated[Sequence[BaseMessage], add_messages]
    user_input: str
    intent: str
    context_memories: list[dict[str, Any]]
    proposed_actions: list[dict[str, Any]]
    requires_confirmation: bool
    final_response: str
    metadata: dict[str, Any]
