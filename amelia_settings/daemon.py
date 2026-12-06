# SPDX-License-Identifier: BSD-3-Clause
"""JSON-RPC 2.0 daemon (amelia-settingsd) for Amelia Shell Settings."""

import dataclasses
import json
import os
import signal
import socket
import sys
import threading
from typing import Any

from .backend import SettingsBackend
from .models import xdg_cache_home


def settings_socket_path() -> str:
    return os.path.join(xdg_cache_home(), "amelia-shell", "settings.sock")


class SettingsRpcHandler:
    """Handles newline-delimited JSON-RPC 2.0 requests."""

    def __init__(self, backend: SettingsBackend | None = None) -> None:
        self.backend = backend or SettingsBackend()

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any]:
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        try:
            if method == "sections.list":
                res = {
                    "sections": [
                        dataclasses.asdict(s) for s in self.backend.list_sections()
                    ]
                }
            elif method == "items.list":
                section_id = params.get("section_id")
                items = self.backend.list_items(section_id=section_id)
                res = {
                    "items": [
                        {
                            **dataclasses.asdict(item),
                            "value": self.backend.get_value(item.key),
                        }
                        for item in items
                    ]
                }
            elif method == "setting.get":
                key = params.get("key", "")
                res = {"key": key, "value": self.backend.get_value(key)}
            elif method == "setting.set":
                key = params.get("key", "")
                ok, msg = self.backend.set_value(key, params.get("value"))
                res = {"ok": ok, "message": msg, "key": key}
            elif method == "setting.action":
                key = params.get("key", "")
                ok, msg = self.backend.trigger_action(key)
                res = {"ok": ok, "message": msg, "key": key}
            elif method == "search.query":
                query = params.get("query", "")
                res = {
                    "items": [
                        dataclasses.asdict(item) for item in self.backend.search(query)
                    ]
                }
            elif method == "index.export":
                path = self.backend.export_search_index()
                res = {"path": path}
            else:
                return self._error(req_id, -32601, f"Method not found: {method}")
            return {"jsonrpc": "2.0", "id": req_id, "result": res}
        except KeyError as exc:
            return self._error(req_id, -32602, str(exc))
        except Exception as exc:  # noqa: BLE001
            return self._error(req_id, -32000, str(exc))

    @staticmethod
    def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": message},
        }


def _serve_client(conn: socket.socket, handler: SettingsRpcHandler) -> None:
    with conn:
        reader = conn.makefile("r", encoding="utf-8")
        writer = conn.makefile("w", encoding="utf-8")
        for line in reader:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                resp = SettingsRpcHandler._error(None, -32700, f"Parse error: {exc}")
            else:
                resp = handler.handle_request(req)
            writer.write(json.dumps(resp) + "\n")
            writer.flush()


def main(argv: list[str] | None = None) -> int:
    _ = argv
    sock_path = settings_socket_path()
    os.makedirs(os.path.dirname(sock_path), exist_ok=True)
    if os.path.exists(sock_path):
        os.unlink(sock_path)

    backend = SettingsBackend()
    backend.export_search_index()
    handler = SettingsRpcHandler(backend)

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(sock_path)
    server.listen(16)

    stop = threading.Event()

    def _on_sig(_signum: int, _frame: Any) -> None:
        stop.set()
        try:
            server.close()
        except OSError:
            pass

    signal.signal(signal.SIGINT, _on_sig)
    signal.signal(signal.SIGTERM, _on_sig)

    while not stop.is_set():
        try:
            conn, _ = server.accept()
        except OSError:
            break
        threading.Thread(
            target=_serve_client, args=(conn, handler), daemon=True
        ).start()

    if os.path.exists(sock_path):
        try:
            os.unlink(sock_path)
        except OSError:
            pass
    return 0
