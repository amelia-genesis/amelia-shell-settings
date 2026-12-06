# SPDX-License-Identifier: BSD-3-Clause
"""Pluggable settings provider interface."""

from abc import ABC, abstractmethod
from typing import Any

from ..models import SettingItem


class SettingsProvider(ABC):
    """Base class for Amelia Settings backend providers."""

    id: str = "base"
    name: str = "Base Provider"

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider's underlying subsystem is usable."""

    @abstractmethod
    def get_value(self, item: SettingItem) -> Any:
        """Read the current value for a setting item."""

    @abstractmethod
    def set_value(self, item: SettingItem, value: Any) -> tuple[bool, str]:
        """Apply a new value for a setting item. Returns (ok, message)."""

    def trigger_action(self, item: SettingItem) -> tuple[bool, str]:
        """Execute an action-type setting item."""
        return False, f"No action handler for {item.key}"
