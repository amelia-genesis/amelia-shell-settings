# SPDX-License-Identifier: BSD-3-Clause
"""Linux system settings provider (NetworkManager, BlueZ, PipeWire, systemd)."""

import json
import os
import shutil
import subprocess
from typing import Any

from ..models import SettingItem, xdg_config_home
from .base import SettingsProvider


def _read_os_pretty_name() -> str:
    try:
        with open("/etc/os-release", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "Amelia Linux"


def _read_timezone() -> str:
    if os.path.isfile("/etc/timezone"):
        try:
            with open("/etc/timezone", "r", encoding="utf-8") as fh:
                tz = fh.read().strip()
            if tz:
                return tz
        except OSError:
            pass
    if shutil.which("timedatectl"):
        try:
            out = subprocess.check_output(
                ["timedatectl", "show", "-p", "Timezone", "--value"],
                text=True,
                timeout=2,
            ).strip()
            if out:
                return out
        except (OSError, subprocess.SubprocessError):
            pass
    return "UTC"


def _system_state_file() -> str:
    return os.path.join(xdg_config_home(), "amelia-shell", "system-settings.json")


class SystemSettingsProvider(SettingsProvider):
    id = "system"
    name = "Linux System"

    def is_available(self) -> bool:
        return True

    def _load_state(self) -> dict[str, Any]:
        path = _system_state_file()
        if not os.path.isfile(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_state(self, state: dict[str, Any]) -> None:
        path = _system_state_file()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.tmp.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
        os.replace(tmp, path)

    def get_value(self, item: SettingItem) -> Any:
        if item.key == "about.os.name":
            return _read_os_pretty_name()
        if item.key == "about.os.kernel":
            return os.uname().release
        if item.key == "system.datetime.timezone":
            return _read_timezone()
        if item.key == "system.locale.current":
            return os.environ.get("LANG", "en_US.UTF-8")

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
        # TODO: Wire NetworkManager D-Bus, BlueZ D-Bus, wpctl, powerprofilesctl.
        return True, "Saved"
