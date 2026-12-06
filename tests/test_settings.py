# SPDX-License-Identifier: BSD-3-Clause
"""Unit tests for Amelia Shell Settings IA, providers, backend, and RPC."""

import json
import os
import tempfile
import unittest

from amelia_settings.backend import SettingsBackend
from amelia_settings.daemon import SettingsRpcHandler
from amelia_settings.routes import SECTIONS, SETTING_ITEMS, get_section


class TestRoutesAndBackend(unittest.TestCase):
    def test_sections_have_unique_ids(self) -> None:
        ids = [s.id for s in SECTIONS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIsNotNone(get_section("device"))
        self.assertIsNotNone(get_section("personalization"))

    def test_items_reference_valid_sections(self) -> None:
        valid_sections = {s.id for s in SECTIONS}
        for item in SETTING_ITEMS:
            self.assertIn(item.section_id, valid_sections)

    def test_search_and_export_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["XDG_CONFIG_HOME"] = tmp
            os.environ["XDG_CACHE_HOME"] = tmp
            backend = SettingsBackend()

            results = backend.search("night light")
            self.assertTrue(any(i.key == "ash.display.night_light.enabled" for i in results))

            out = backend.export_search_index()
            self.assertTrue(os.path.isfile(out))
            with open(out, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertGreaterEqual(len(data["sections"]), 8)
            self.assertGreaterEqual(len(data["items"]), 10)

    def test_rpc_get_and_set(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["XDG_CONFIG_HOME"] = tmp
            os.environ["XDG_CACHE_HOME"] = tmp
            handler = SettingsRpcHandler(SettingsBackend())

            resp_set = handler.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "setting.set",
                    "params": {"key": "ash.notifications.dnd", "value": True},
                }
            )
            self.assertTrue(resp_set["result"]["ok"])

            resp_get = handler.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "setting.get",
                    "params": {"key": "ash.notifications.dnd"},
                }
            )
            self.assertTrue(resp_get["result"]["value"])

            resp_ro = handler.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "setting.set",
                    "params": {"key": "about.os.name", "value": "Other"},
                }
            )
            self.assertFalse(resp_ro["result"]["ok"])


if __name__ == "__main__":
    unittest.main()
