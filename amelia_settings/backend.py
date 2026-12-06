# SPDX-License-Identifier: BSD-3-Clause
"""Core backend aggregating providers, search, and launcher index export."""

import dataclasses
import json
import os
from typing import Any

from .models import SectionSpec, SettingItem, xdg_cache_home
from .providers import AshSettingsProvider, SettingsProvider, SystemSettingsProvider
from .routes import SECTIONS, SETTING_ITEMS


def settings_index_path() -> str:
    return os.path.join(xdg_cache_home(), "amelia-shell", "settings-index.json")


class SettingsBackend:
    """Central settings coordinator."""

    def __init__(self, providers: list[SettingsProvider] | None = None) -> None:
        default_providers: list[SettingsProvider] = [
            AshSettingsProvider(),
            SystemSettingsProvider(),
        ]
        self._providers: dict[str, SettingsProvider] = {
            p.id: p for p in (providers if providers is not None else default_providers)
        }
        self._items_by_key: dict[str, SettingItem] = {
            item.key: item for item in SETTING_ITEMS
        }

    def list_sections(self) -> tuple[SectionSpec, ...]:
        return SECTIONS

    def list_items(self, section_id: str | None = None) -> list[SettingItem]:
        if section_id is None:
            return list(SETTING_ITEMS)
        return [item for item in SETTING_ITEMS if item.section_id == section_id]

    def get_item(self, key: str) -> SettingItem | None:
        return self._items_by_key.get(key)

    def get_value(self, key: str) -> Any:
        item = self.get_item(key)
        if not item:
            raise KeyError(f"Unknown setting key: {key}")
        provider = self._providers.get(item.provider_id)
        if not provider:
            return item.default_value
        return provider.get_value(item)

    def set_value(self, key: str, value: Any) -> tuple[bool, str]:
        item = self.get_item(key)
        if not item:
            return False, f"Unknown setting key: {key}"
        provider = self._providers.get(item.provider_id)
        if not provider:
            return False, f"Missing provider: {item.provider_id}"
        return provider.set_value(item, value)

    def trigger_action(self, key: str) -> tuple[bool, str]:
        item = self.get_item(key)
        if not item:
            return False, f"Unknown setting key: {key}"
        provider = self._providers.get(item.provider_id)
        if not provider:
            return False, f"Missing provider: {item.provider_id}"
        return provider.trigger_action(item)

    def search(self, query: str) -> list[SettingItem]:
        q = query.strip().lower()
        if not q:
            return []
        matches: list[SettingItem] = []
        for item in SETTING_ITEMS:
            haystack = " ".join(
                (item.title, item.subtitle, item.key, *item.keywords)
            ).lower()
            if q in haystack:
                matches.append(item)
        return matches

    def export_search_index(self, output_path: str | None = None) -> str:
        """Write settings-index.json for Amelia Shell Launcher integration."""
        target = output_path or settings_index_path()
        os.makedirs(os.path.dirname(target), exist_ok=True)
        payload = {
            "sections": [dataclasses.asdict(s) for s in SECTIONS],
            "items": [
                {
                    "id": item.id,
                    "key": item.key,
                    "section_id": item.section_id,
                    "subpage_id": item.subpage_id,
                    "title": item.title,
                    "subtitle": item.subtitle,
                    "keywords": list(item.keywords),
                    "uri": f"amelia-settings://{item.section_id}/{item.subpage_id}",
                }
                for item in SETTING_ITEMS
            ],
        }
        tmp = f"{target}.tmp.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        os.replace(tmp, target)
        return target
