"""SkilLab-capture: pull style signals from sources the user explicitly opted in.

Nothing is captured by default. Only shared conversations and past work the user selects are read, through
source adapters for the existing MCP/HTTP doors (Router, hub, test, supporting tools).
"""

from .consent import ConsentRecord, ConsentStore
from .pipeline import capture
from .signals import SIGNAL_KINDS, Provenance, StyleSignal
from .sources import (
           SOURCES,
           ItemNotFound,
           SourceAdapter,
           SourceError,
           SourceItem,
           SourceUnavailable,
           get_adapter,
)

__all__ = [
           "SIGNAL_KINDS",
           "SOURCES",
           "ConsentRecord",
           "ConsentStore",
           "ItemNotFound",
           "Provenance",
           "SourceAdapter",
           "SourceError",
           "SourceItem",
           "SourceUnavailable",
           "StyleSignal",
           "capture",
           "get_adapter",
]
