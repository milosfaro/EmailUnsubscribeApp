"""emailtools package: canonical implementations and compatibility helpers.

Exports the canonical class names implemented in the package.
"""

from .imap_client import ImapSession, ImapUtils
from .llm import OllamaClient
from .notifier import NotificationService
from .reporting import Reporter

__all__ = [
    "ImapSession",
    "ImapUtils",
    "OllamaClient",
    "NotificationService",
    "Reporter",
    "core",
    "auth",
    "cli"
]
