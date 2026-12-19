"""本地账号仓储，保存密码摘要、战绩和关联录像。"""
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets


class AccountRepository:
    def __init__(self, path):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"users": {}, "settled": []}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def _hash(self, password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex()

    def register(self, username, password):
        if not re.fullmatch(r"[\w-]{2,32}", username) or len(password) < 6:
            raise ValueError("用户名为 2–32 个字符，密码至少 6 位。")
        if username in self.data["users"]:
            raise ValueError("用户名已存在。")
        salt = secrets.token_hex(16)
        self.data["users"][username] = {"salt": salt, "hash": self._hash(password,salt),
                                          "games": 0, "wins": 0, "recordings": []}
        self._save()

    def authenticate(self, username, password):
        entry = self.data["users"].get(username)
        return bool(entry and hmac.compare_digest(entry["hash"], self._hash(password,entry["salt"])))

    def stats(self, username):
        record = self.data["users"].get(username, {})
        return record.get("games", 0), record.get("wins", 0)

    def settle(self, match_id, players, winner):
        if match_id in self.data["settled"]:
            return
        users = self.data["users"]
        for color, player in players.items():
            if player.username in users:
                record = users[player.username]
                record["games"] += 1
                record["wins"] += int(color == winner)
        self.data["settled"].append(match_id)
        self._save()

    def associate(self, players, path):
        for player in players.values():
            if player.username:
                records = self.data["users"][player.username]["recordings"]
                if path not in records:
                    records.append(path)
        self._save()

    def recordings(self, username):
        return list(self.data["users"][username]["recordings"])
