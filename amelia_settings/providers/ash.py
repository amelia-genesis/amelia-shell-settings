# SPDX-License-Identifier: BSD-3-Clause
"""Ash compositor / shell settings provider.

Currently persists state in ~/.config/amelia-shell/settings-state.json and
wires local helpers (wallpaper picker, gsettings color-scheme) while
awaiting the C++ org.amelia.Settings1 D-Bus bridge in amelia-shell.
"""

import json
import os
import shutil
import subprocess
from typing import Any

from ..models import SettingItem, xdg_config_home
from .base import SettingsProvider


def _state_file() -> str:
    return os.path.join(xdg_config_home(), "amelia-shell", "settings-state.json")


class AshSettingsProvider(SettingsProvider):
    id = "ash"
    name = "Amelia Shell (Ash)"

    def is_available(self) -> bool:
        return True

    def _load_state(self) -> dict[str, Any]:
        path = _state_file()
        if not os.path.isfile(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_state(self, state: dict[str, Any]) -> None:
        path = _state_file()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.tmp.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
        os.replace(tmp, path)

    def get_value(self, item: SettingItem) -> Any:
        state = self._load_state()
        if item.key in state:
            return state[item.key]
        return item.default_value

    def set_value(self, item: SettingItem, value: Any) -> tuple[bool, str]:
        if item.read_only:
            return False, f"{item.key} is read-only"

        state = self._load_state()
        state[item.key] = value
        self._save_state(state)

        if item.key == "ash.personalization.dark_mode" and shutil.which("gsettings"):
            scheme = "prefer-dark" if bool(value) else "prefer-light"
            subprocess.Popen(
                ["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", scheme],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        # TODO(amelia-shell): Forward ash.* changes over org.amelia.Settings1 D-Bus.
        return True, "Saved"

    def trigger_action(self, item: SettingItem) -> tuple[bool, str]:
        if item.key == "ash.personalization.wallpaper":
            picker = shutil.which("amelia-wallpaper-picker")
            if picker:
                subprocess.Popen(
                    [picker],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True, "Opened Amelia Wallpaper Picker"
            return False, "amelia-wallpaper-picker not installed"
        return super().trigger_action(item)
