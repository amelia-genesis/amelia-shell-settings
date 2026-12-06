# SPDX-License-Identifier: BSD-3-Clause
"""Data models for Amelia Shell Settings (aligned with ChromeOS IA)."""

from dataclasses import dataclass, field
import os
from typing import Any


def xdg_config_home() -> str:
    return os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )


def xdg_cache_home() -> str:
    return os.environ.get("XDG_CACHE_HOME") or os.path.join(
        os.path.expanduser("~"), ".cache"
    )


@dataclass(frozen=True)
class SettingItem:
    """Represents an individual setting row mapped to ChromeOS setting IDs."""

    id: int
    key: str
    section_id: str
    subpage_id: str
    title: str
    subtitle: str = ""
    control_type: str = "action"  # toggle | choice | slider | action | info
    provider_id: str = "system"
    default_value: Any = None
    choices: tuple[tuple[str, str], ...] = ()
    keywords: tuple[str, ...] = ()
    read_only: bool = False


@dataclass(frozen=True)
class SubpageSpec:
    """ChromeOS Settings subpage (e.g. device/display, network/wifi)."""

    id: str
    mojom_id: int
    section_id: str
    title: str
    icon_name: str
    subtitle: str = ""


@dataclass(frozen=True)
class SectionSpec:
    """Top-level ChromeOS Settings section in the navigation sidebar."""

    id: str
    mojom_id: int
    title: str
    icon_name: str
    subtitle: str = ""
    subpages: tuple[SubpageSpec, ...] = field(default_factory=tuple)
