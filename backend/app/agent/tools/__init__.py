"""
NexusBrain Tools Package.
Auto-registers all tools in ToolRegistry upon import.
"""

from app.agent.tools.base import ToolDefinition, ToolRegistry
from app.agent.tools import calendar_tool, email_tool, task_tool

__all__ = ["ToolDefinition", "ToolRegistry"]
