"""Simple username/password store for demos (JSON file). Not for production."""
import json
from pathlib import Path

import pandas as pd
from werkzeug.security import check_password_hash, generate_password_hash

USERS_PATH = Path(__file__).resolve().parent / "data" / "users.json"


def _ensure_file():
    USERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not USERS_PATH.exists():
        USERS_PATH.write_text(json.dumps({"users": [], "next_id": None}, indent=2), encoding="utf-8")


def _read():
    _ensure_file()
    return json.loads(USERS_PATH.read_text(encoding="utf-8"))


def _write(data):
    USERS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def next_user_id() -> int:
    """MovieLens small uses 1..610; new app users get 611+."""
    ratings_path = Path(__file__).resolve().parent / "data" / "ratings.csv"
    rmax = 0
    if ratings_path.exists():
        r = pd.read_csv(ratings_path, usecols=["userId"])
        rmax = int(r["userId"].max())
    data = _read()
    umax = 0
    for u in data.get("users", []):
        umax = max(umax, int(u["user_id"]))
    return max(rmax, umax) + 1


def register_user(username: str, password: str) -> int:
    data = _read()
    uname = username.strip().lower()
    for u in data.get("users", []):
        if u["username"].lower() == uname:
            raise ValueError("Username already taken")
    uid = next_user_id()
    entry = {
        "user_id": uid,
        "username": username.strip(),
        "password_hash": generate_password_hash(password),
    }
    users = data.setdefault("users", [])
    users.append(entry)
    data["next_id"] = uid + 1
    _write(data)
    return uid


def verify_login(username: str, password: str):
    data = _read()
    uname = username.strip().lower()
    for u in data.get("users", []):
        if u["username"].lower() == uname:
            if check_password_hash(u["password_hash"], password):
                return int(u["user_id"])
            return None
    return None


def get_username(user_id: int):
    data = _read()
    for u in data.get("users", []):
        if int(u["user_id"]) == int(user_id):
            return u["username"]
    return None
