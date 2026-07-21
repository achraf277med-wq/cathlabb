"""
Authentification des utilisateurs.
Mots de passe haches avec PBKDF2-HMAC-SHA256 + sel aleatoire (stdlib uniquement,
aucune dependance externe requise).
"""

from __future__ import annotations

import hashlib
import os
from typing import Optional

from app import database as db

_ITERATIONS = 200_000


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, _ = stored.split("$")
    except ValueError:
        return False
    salt = bytes.fromhex(salt_hex)
    return _hash_password(password, salt) == stored


def user_count() -> int:
    row = db.query_one("SELECT COUNT(*) AS c FROM Users")
    return row["c"] if row else 0


def create_user(username: str, password: str, role: str = "operator") -> int:
    return db.execute(
        "INSERT INTO Users(username, password_hash, role) VALUES (?, ?, ?)",
        (username.strip(), _hash_password(password), role),
    )


def authenticate(username: str, password: str) -> Optional[dict]:
    row = db.query_one("SELECT * FROM Users WHERE username = ?", (username.strip(),))
    if row is None:
        return None
    if not _verify_password(password, row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


def change_password(user_id: int, new_password: str) -> None:
    db.execute(
        "UPDATE Users SET password_hash = ? WHERE id = ?",
        (_hash_password(new_password), user_id),
    )


def list_users() -> list:
    return db.query("SELECT id, username, role, created_at FROM Users ORDER BY username")


def delete_user(user_id: int) -> None:
    db.execute("DELETE FROM Users WHERE id = ?", (user_id,))
