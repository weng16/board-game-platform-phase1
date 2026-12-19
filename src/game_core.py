from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

EMPTY, BLACK, WHITE = ".", "B", "W"
MAX_UNDO = 3
Position = Tuple[int, int]


def opponent(color: str) -> str:
    return WHITE if color == BLACK else BLACK


def color_name(color: str) -> str:
    return "黑方" if color == BLACK else "白方"


@dataclass
class GameMemento:
    # 备忘录：保存一次有效操作前的局面快照。
    board: List[List[str]]
    current_player: str
    consecutive_passes: int
    winner: Optional[str]
    ended: bool
    message: str


class BaseGame(ABC):
    # 棋局抽象类，封装交替落子、悔棋、认负和终局的公共流程。
    game_type = "base"
    game_name = "棋类游戏"

    def __init__(self, size: int) -> None:
        if not 8 <= size <= 19:
            raise ValueError("棋盘大小必须在 8 到 19 之间。")
        self.size = size
        self.board: List[List[str]] = [[EMPTY] * size for _ in range(size)]
        self.current_player = BLACK
        self.consecutive_passes = 0
        self.winner: Optional[str] = None
        self.ended = False
        self.message = "游戏已开始，黑方先行。"
        self._history: List[GameMemento] = []
        self.undo_used = 0

    def _make_memento(self) -> GameMemento:
        return GameMemento([row[:] for row in self.board], self.current_player,
                           self.consecutive_passes, self.winner, self.ended, self.message)

    def _restore(self, memento: GameMemento) -> None:
        self.board = [row[:] for row in memento.board]
        self.current_player = memento.current_player
        self.consecutive_passes = memento.consecutive_passes
        self.winner = memento.winner
        self.ended = memento.ended
        self.message = memento.message

    def _check_position(self, row: int, col: int) -> Optional[str]:
        if self.ended:
            return "本局已结束，请使用 start 开始新游戏。"
        if not (0 <= row < self.size and 0 <= col < self.size):
            return "落子位置超出棋盘范围。"
        if self.board[row][col] != EMPTY:
            return "该位置已有棋子，不能重复落子。"
        return None

    def place(self, row: int, col: int) -> str:
        # 模板方法：检查、保存快照、执行具体落子规则、切换行棋方。
        error = self._check_position(row, col)
        if error:
            return error
        before = self._make_memento()
        result = self._place_by_rule(row, col)
        if result.startswith("错误："):
            self._restore(before)
            return result[3:]
        self._history.append(before)
        self.consecutive_passes = 0
        if not self.ended:
            result += self._advance_turn()
        return result

    def _advance_turn(self) -> str:
        self.current_player = opponent(self.current_player)
        return ""

    def legal_moves(self, color: Optional[str] = None) -> List[Position]:
        if self.ended:
            return []
        return [(r, c) for r in range(self.size) for c in range(self.size)
                if self.board[r][c] == EMPTY]

    @abstractmethod
    def _place_by_rule(self, row: int, col: int) -> str:
        pass

    def pass_turn(self) -> str:
        return "当前游戏不支持虚着。"

    def undo(self) -> str:
        if self.undo_used >= MAX_UNDO:
            return f"悔棋失败：每局最多悔棋 {MAX_UNDO} 次。"
        if not self._history:
            return "悔棋失败：当前没有可悔的操作。"
        self._restore(self._history.pop())
        self.undo_used += 1
        return f"悔棋成功，还可悔棋 {MAX_UNDO - self.undo_used} 次。"

    def resign(self) -> str:
        if self.ended:
            return "本局已结束，不能再认负。"
        self.winner = opponent(self.current_player)
        self.ended = True
        self.message = f"{color_name(self.current_player)}投子认负，{color_name(self.winner)}获胜。"
        return self.message

    def _board_full(self) -> bool:
        return all(cell != EMPTY for row in self.board for cell in row)

    def to_dict(self) -> Dict:
        return {"game_type": self.game_type, "size": self.size, "board": self.board,
                "current_player": self.current_player, "consecutive_passes": self.consecutive_passes,
                "winner": self.winner, "ended": self.ended, "message": self.message,
                "undo_used": self.undo_used}

    def load_dict(self, data: Dict) -> None:
        if data.get("game_type") != self.game_type or data.get("size") != self.size:
            raise ValueError("存档游戏类型或棋盘大小不匹配。")
        board = data.get("board")
        if (not isinstance(board, list) or len(board) != self.size
                or any(not isinstance(row, list) or len(row) != self.size for row in board)):
            raise ValueError("存档中的棋盘数据不合法。")
        if any(cell not in (EMPTY, BLACK, WHITE) for row in board for cell in row):
            raise ValueError("存档中存在非法棋子。")
        self.board = [row[:] for row in board]
        if data.get("current_player") not in (BLACK, WHITE) or data.get("winner") not in (None, BLACK, WHITE):
            raise ValueError("存档中的行棋方或胜方不合法。")
        self.current_player = data["current_player"]
        self.consecutive_passes = int(data.get("consecutive_passes", 0))
        self.winner = data.get("winner")
        self.ended = bool(data.get("ended", False))
        self.message = data.get("message", "已读取存档。")
        self.undo_used = int(data.get("undo_used", 0))
        self._history.clear()


class GomokuGame(BaseGame):
    game_type, game_name = "gomoku", "五子棋"

    def _place_by_rule(self, row: int, col: int) -> str:
        color = self.current_player
        self.board[row][col] = color
        if self._has_five(row, col, color):
            self.winner, self.ended = color, True
            self.message = f"{color_name(color)}在 ({row + 1}, {col + 1}) 连成五子，获胜！"
            return self.message
        if self._board_full():
            self.ended, self.message = True, "棋盘已满，平局。"
            return self.message
        return f"{color_name(color)}在 ({row + 1}, {col + 1}) 落子成功。"

    def _has_five(self, row: int, col: int, color: str) -> bool:
        for dr, dc in ((1, 0), (0, 1), (1, 1), (1, -1)):
            count = 1
            for sign in (1, -1):
                r, c = row + sign * dr, col + sign * dc
                while 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == color:
                    count += 1; r += sign * dr; c += sign * dc
            if count >= 5:
                return True
        return False


class GoGame(BaseGame):
    game_type, game_name = "go", "围棋"

    def _neighbors(self, row: int, col: int):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r, c = row + dr, col + dc
            if 0 <= r < self.size and 0 <= c < self.size:
                yield r, c

    def legal_moves(self, color: Optional[str] = None) -> List[Position]:
        if self.ended:
            return []
        before = self._make_memento()
        valid = []
        try:
            for r, c in super().legal_moves():
                self.current_player = color or before.current_player
                if not self._place_by_rule(r, c).startswith("错误："):
                    valid.append((r, c))
                self._restore(before)
        finally:
            self._restore(before)
        return valid

    def _group_and_liberties(self, row: int, col: int) -> Tuple[set[Position], set[Position]]:
        color = self.board[row][col]
        group, liberties, pending = set(), set(), [(row, col)]
        while pending:
            r, c = pending.pop()
            if (r, c) in group:
                continue
            group.add((r, c))
            for nr, nc in self._neighbors(r, c):
                if self.board[nr][nc] == color and (nr, nc) not in group:
                    pending.append((nr, nc))
                elif self.board[nr][nc] == EMPTY:
                    liberties.add((nr, nc))
        return group, liberties

    def _place_by_rule(self, row: int, col: int) -> str:
        color = self.current_player
        self.board[row][col] = color
        captured = 0
        for nr, nc in list(self._neighbors(row, col)):
            if self.board[nr][nc] == opponent(color):
                group, liberties = self._group_and_liberties(nr, nc)
                if not liberties:
                    captured += len(group)
                    for gr, gc in group:
                        self.board[gr][gc] = EMPTY
        _, own_liberties = self._group_and_liberties(row, col)
        if not own_liberties:
            return "错误：该落子会形成无气的自杀棋。"
        text = f"{color_name(color)}在 ({row + 1}, {col + 1}) 落子成功。"
        return text + (f" 提走对方 {captured} 枚棋子。" if captured else "")

    def pass_turn(self) -> str:
        if self.ended:
            return "本局已结束，请使用 start 开始新游戏。"
        self._history.append(self._make_memento())
        player = self.current_player
        self.consecutive_passes += 1
        self.current_player = opponent(player)
        if self.consecutive_passes >= 2 or self._board_full():
            black = sum(cell == BLACK for row in self.board for cell in row)
            white = sum(cell == WHITE for row in self.board for cell in row)
            self.ended = True
            if black == white:
                self.message = f"双方连续虚着，数子结果黑 {black}、白 {white}，平局。"
            else:
                self.winner = BLACK if black > white else WHITE
                self.message = f"双方连续虚着，按数子法黑 {black}、白 {white}，{color_name(self.winner)}获胜。"
            return self.message
        return f"{color_name(player)}选择虚着，轮到{color_name(self.current_player)}。"


class OthelloGame(BaseGame):
    """黑白棋（Reversi）：夹住异色棋子才可落子。"""
    game_type, game_name = "othello", "黑白棋"
    DIRECTIONS = [(r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if (r, c) != (0, 0)]

    def __init__(self, size: int = 8) -> None:
        if size % 2:
            raise ValueError("黑白棋必须使用偶数边长棋盘（推荐 8）。")
        super().__init__(size)
        a = size // 2 - 1
        self.board[a][a] = self.board[a + 1][a + 1] = WHITE
        self.board[a][a + 1] = self.board[a + 1][a] = BLACK

    def flips(self, row: int, col: int, color: str) -> List[Position]:
        if not (0 <= row < self.size and 0 <= col < self.size) or self.board[row][col] != EMPTY:
            return []
        result = []
        for dr, dc in self.DIRECTIONS:
            line = []
            r, c = row + dr, col + dc
            while 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == opponent(color):
                line.append((r, c))
                r, c = r + dr, c + dc
            if line and 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == color:
                result.extend(line)
        return result

    def legal_moves(self, color: Optional[str] = None) -> List[Position]:
        if self.ended:
            return []
        return [(r, c) for r, c in super().legal_moves()
                if self.flips(r, c, color or self.current_player)]

    def _place_by_rule(self, row: int, col: int) -> str:
        color = self.current_player
        flipped = self.flips(row, col, color)
        if not flipped:
            return "错误：该位置不能夹住对手棋子，属于非法落子。"
        self.board[row][col] = color
        for r, c in flipped:
            self.board[r][c] = color
        self.message = f"{color_name(color)}在 ({row+1}, {col+1}) 落子，翻转 {len(flipped)} 枚棋子。"
        return self.message

    def _advance_turn(self) -> str:
        previous = self.current_player
        other = opponent(previous)
        if self.legal_moves(other):
            self.current_player = other
            return ""
        if self.legal_moves(previous):
            message = f"{color_name(other)}无合法棋步，自动弃权，{color_name(previous)}继续行棋。"
            self.message += " " + message
            return " " + message
        black = sum(row.count(BLACK) for row in self.board)
        white = sum(row.count(WHITE) for row in self.board)
        self.ended = True
        self.winner = BLACK if black > white else WHITE if white > black else None
        result = color_name(self.winner) + "获胜" if self.winner else "平局"
        reason = "棋盘已满" if self._board_full() else "双方都无合法棋步"
        self.message = f"{reason}，黑 {black}、白 {white}，{result}。"
        return " " + self.message


class GameFactory:
    """工厂模式：客户端只根据游戏类型获取统一 BaseGame 对象。"""
    @staticmethod
    def create(game_type: str, size: int) -> BaseGame:
        mapping = {"gomoku": GomokuGame, "go": GoGame, "othello": OthelloGame}
        if game_type not in mapping:
            raise ValueError("游戏类型必须为 gomoku、go 或 othello。")
        return mapping[game_type](size)


class GamePlatform:
    """平台门面：供客户端调用，屏蔽不同棋种的具体实现。"""
    def __init__(self) -> None:
        self.game: Optional[BaseGame] = None

    def start(self, game_type: str, size: int) -> str:
        self.game = GameFactory.create(game_type, size)
        return f"已开始{self.game.game_name}，棋盘大小为 {size}x{size}。"

    def save(self, file_path: str) -> str:
        if not self.game:
            return "保存失败：当前没有正在进行的游戏。"
        try:
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            Path(file_path).write_text(json.dumps(self.game.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
            return f"局面已保存到：{file_path}"
        except OSError as error:
            return f"保存失败：{error}"

    def load(self, file_path: str) -> str:
        try:
            data = json.loads(Path(file_path).read_text(encoding="utf-8"))
            loaded = GameFactory.create(data["game_type"], int(data["size"]))
            loaded.load_dict(data)
            self.game = loaded
            return f"局面读取成功：{file_path}"
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
            return f"读取失败：{error}"
