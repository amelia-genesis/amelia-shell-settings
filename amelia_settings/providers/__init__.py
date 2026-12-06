# SPDX-License-Identifier: BSD-3-Clause
"""Provider registry for Amelia Settings."""

from .ash import AshSettingsProvider
from .base import SettingsProvider
from .system import SystemSettingsProvider

__all__ = [
    "SettingsProvider",
    "AshSettingsProvider",
    "SystemSettingsProvider",
]
