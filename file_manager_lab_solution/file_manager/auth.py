from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .config import DEFAULT_QUOTA_BYTES, USERS_DB, WORKSPACE_ROOT


class AuthManager:
    def __init__(self, users_db: Path = USERS_DB, workspace_root: Path = WORKSPACE_ROOT):
        self.users_db = users_db
        self.workspace_root = workspace_root

    def _load_users(self) -> dict:
        with self.users_db.open("r", encoding="utf-8") as users_file:
            return json.load(users_file)

    def _save_users(self, users: dict) -> None:
        with self.users_db.open("w", encoding="utf-8") as users_file:
            json.dump(users, users_file, ensure_ascii=False, indent=4)
            users_file.write("\n")

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def register(self, username: str, password: str, quota_bytes: int | None = None) -> str:
        username = username.strip()
        if not username:
            raise ValueError("Имя пользователя не должно быть пустым")
        if any(symbol in username for symbol in "\\/ "):
            raise ValueError("Имя пользователя содержит недопустимые символы")

        users = self._load_users()
        if username in users:
            raise ValueError("Пользователь уже существует")

        user_root = self.workspace_root / username
        user_root.mkdir(parents=True, exist_ok=True)
        users[username] = {
            "password_hash": self._hash_password(password),
            "quota_bytes": int(quota_bytes or DEFAULT_QUOTA_BYTES),
        }
        self._save_users(users)
        return username

    def login(self, username: str, password: str) -> dict:
        users = self._load_users()
        user = users.get(username)
        if user is None:
            raise ValueError("Пользователь не найден")
        if user["password_hash"] != self._hash_password(password):
            raise ValueError("Неверный пароль")
        return {
            "username": username,
            "root": (self.workspace_root / username).resolve(),
            "quota_bytes": int(user["quota_bytes"]),
        }
