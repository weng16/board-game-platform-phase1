"""对局、角色、账户和录像的统一门面。"""
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
from uuid import uuid4
from .accounts import AccountRepository
from .game_core import BLACK, WHITE, GameFactory, GameMemento, GamePlatform, color_name
from .players import Player, RandomAI, RuleAI, MCTSAI


class Replay:
    def __init__(self, frames):
        if not frames:
            raise ValueError("录像为空。")
        self.frames, self.index = deepcopy(frames), 0

    def step(self, delta):
        self.index = max(0, min(len(self.frames)-1, self.index + delta))

    def view(self):
        frame = self.frames[self.index]
        data = frame["state"]
        game = GameFactory.create(data["game_type"], data["size"])
        game.load_dict(data)
        return game, f"录像 {self.index}/{len(self.frames)-1}：{frame['action']}"


class SessionPlatform(GamePlatform):
    def __init__(self, account_path="data/accounts.json"):
        super().__init__()
        self.accounts = AccountRepository(account_path)
        self.identities = {BLACK: None, WHITE: None}
        self.players = {BLACK: Player(), WHITE: Player()}
        self.strategies = {"ai1": RandomAI(), "ai2": RuleAI(), "ai3": MCTSAI()}
        self.frames, self.match_id = [], ""

    def identify(self, color, username=None, password=None):
        if self.game and not self.game.ended:
            raise ValueError("请在开局前登录或退出账号。")
        if username is not None:
            if not self.accounts.authenticate(username, password):
                raise ValueError("用户名或密码错误。")
            if username in (self.identities[c] for c in self.identities if c != color):
                raise ValueError("同一账号不能同时占用两个座位。")
        self.identities[color] = username

    def start(self, game_type, size=8, black="human", white="human"):
        if black not in ("human", "ai1", "ai2", "ai3") or white not in ("human", "ai1", "ai2", "ai3"):
            raise ValueError("角色必须是 human、ai1、ai2 或 ai3。")
        if "ai3" in (black,white) and (game_type!="othello" or size!=8):
            raise ValueError("三级 AI 支持标准 8×8 黑白棋。")
        message = super().start(game_type, size)
        self.players = {BLACK: Player(black, self.identities[BLACK] if black=="human" else None),
                        WHITE: Player(white, self.identities[WHITE] if white=="human" else None)}
        self.match_id, self.frames = uuid4().hex, []
        self._record("初始局面")
        return message

    def _record(self, action):
        self.frames.append({"action": action, "state": deepcopy(self.game.to_dict())})

    def perform(self, action, *args):
        game = self.game
        if action == "undo" and game.ended and any(p.username for p in self.players.values()):
            return "本局战绩已结算，不能再悔棋。"
        before = deepcopy(game.to_dict())
        color = game.current_player
        message = getattr(game, action)(*args)
        if before != game.to_dict():
            detail = f" {args[0]+1} {args[1]+1}" if action == "place" else ""
            self._record(f"{color_name(color)} {action}{detail} / {message}")
            if game.ended and any(p.username for p in self.players.values()):
                self.accounts.settle(self.match_id, self.players, game.winner)
        return message

    def ai_step(self):
        game = self.game
        if game.ended or not self.players[game.current_player].is_ai:
            return ""
        player = self.players[game.current_player]
        move = player.choose(game, self.strategies)
        message = self.perform("place", *move) if move is not None else self.perform("pass_turn")
        return f"{player.name}：{message}"

    def auto(self, count=1):
        messages = []
        for _ in range(count):
            message = self.ai_step()
            if not message:
                break
            messages.append(message)
        return "\n".join(messages)

    def player_summary(self):
        parts = []
        for color, player in self.players.items():
            games, wins = self.accounts.stats(player.username)
            stats = f"（{games} 场，{wins} 胜）" if player.username else ""
            parts.append(f"{color_name(color)}：{player.name}{stats}")
        return "  ".join(parts)

    def save(self, file_path):
        if not self.game:
            return "保存失败：当前没有正在进行的游戏。"
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            data = self.game.to_dict()
            data.update({"version": 2, "match_id": self.match_id, "players": {k: asdict(v) for k,v in self.players.items()},
                         "frames": self.frames, "undo_history": [asdict(m) for m in self.game._history]})
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            if any(p.username for p in self.players.values()):
                self.accounts.associate(self.players, str(path.resolve()))
            return f"局面与录像已保存到：{file_path}"
        except (OSError, ValueError) as error:
            return f"保存失败：{error}"

    def load(self, file_path):
        try:
            data = json.loads(Path(file_path).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("存档格式不合法。")
            game = GameFactory.create(data["game_type"], int(data["size"]))
            game.load_dict(data)
            if data.get("version") == 2:
                players = {c: Player(**data["players"][c]) for c in (BLACK, WHITE)}
                if any(p.kind not in ("human","ai1","ai2","ai3") or (p.is_ai and p.username) for p in players.values()):
                    raise ValueError("存档角色不合法。")
                if any(p.kind=="ai3" for p in players.values()) and (game.game_type!="othello" or game.size!=8):
                    raise ValueError("存档中的三级 AI 必须用于 8×8 黑白棋。")
                if any(p.username and self.identities[c] != p.username for c,p in players.items()):
                    raise ValueError("请先登录存档中对应座位的账号。")
                frames = Replay(data["frames"]).frames
                match_id = data["match_id"]
                if not isinstance(match_id, str) or not match_id:
                    raise ValueError("存档编号不合法。")
                game._history = [GameMemento(**m) for m in data.get("undo_history", [])]
            else:
                players = {BLACK: Player(), WHITE: Player()}
                frames = [{"action": "第一阶段存档局面", "state": deepcopy(game.to_dict())}]
                match_id = uuid4().hex
            self.game, self.players, self.frames, self.match_id = game, players, frames, match_id
            return f"局面读取成功：{file_path}"
        except (OSError, ValueError, TypeError, KeyError) as error:
            return f"读取失败：{error}"

    @staticmethod
    def read_replay(file_path):
        data = json.loads(Path(file_path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("录像存档格式不合法。")
        return Replay(data.get("frames", [{"action": "第一阶段存档局面", "state": data}]))
