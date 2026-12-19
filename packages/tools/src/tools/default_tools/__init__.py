"""Small, deterministic utility tools for agent-supplied data."""

from typing import Any

from .data_operations import data_operations
from .date_operations import date_operations
from .math_operations import math_operations
from .text_operations import text_operations
from .validation_operations import validation_operations


class DefaultTools:
    """Framework-neutral facade for general-purpose utility operations."""

    def get_tools(self) -> tuple[Any, ...]:
        return (
            self.math_operations,
            self.data_operations,
            self.date_operations,
            self.text_operations,
            self.validation_operations,
        )

    math_operations = staticmethod(math_operations)
    data_operations = staticmethod(data_operations)
    date_operations = staticmethod(date_operations)
    text_operations = staticmethod(text_operations)
    validation_operations = staticmethod(validation_operations)


__all__ = [
    "DefaultTools",
    "math_operations",
    "data_operations",
    "date_operations",
    "text_operations",
    "validation_operations",
]
