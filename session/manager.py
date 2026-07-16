from __future__ import annotations

import json
import os
from datetime import datetime


class SessionManager:
    """会话持久化管理器，将会话消息以 JSONL 格式存储在 workspace 目录下。"""

    def __init__(self, sessions_dir: str = "workspace/sessions") -> None:
        self.sessions_dir = sessions_dir
        os.makedirs(self.sessions_dir, exist_ok=True)

    def _get_session_path(self, session_key: str) -> str:
        """将 session_key 映射为 JSONL 文件路径。"""
        filename = f"{session_key.replace(':', '_')}.jsonl"
        return os.path.join(self.sessions_dir, filename)

    def save_message(self, session_key: str, message: dict) -> None:
        """追加一条消息到会话文件。"""
        record = {
            **message,
            "timestamp": datetime.now().isoformat(),
        }
        path = self._get_session_path(session_key)

        with open(path, "a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def get_history(self, session_key: str) -> list[dict]:
        """读取会话历史，返回不含 timestamp 的消息列表。"""
        path = self._get_session_path(session_key)
        if not os.path.isfile(path):
            return []

        history: list[dict] = []
        try:
            with open(path, "r", encoding="utf-8") as file:
                for line in file:
                    line = line.strip()
                    if not line:
                        continue
                    record = json.loads(line)
                    if isinstance(record, dict):
                        record.pop("timestamp", None)
                        history.append(record)
        except (OSError, json.JSONDecodeError):
            return []

        return history

    def clear(self, session_key: str) -> None:
        """删除指定会话的文件。"""
        path = self._get_session_path(session_key)
        if os.path.isfile(path):
            os.remove(path)

    def list_sessions(self) -> list[str]:
        """扫描 sessions_dir，返回所有 session_key。"""
        if not os.path.isdir(self.sessions_dir):
            return []

        session_keys: list[str] = []
        for filename in sorted(os.listdir(self.sessions_dir)):
            if not filename.endswith(".jsonl"):
                continue
            session_key = filename[: -len(".jsonl")].replace("_", ":")
            session_keys.append(session_key)

        return session_keys
