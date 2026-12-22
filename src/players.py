"""玩家与 AI 使用统一角色接口，AI 算法可独立替换。"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import random

from .game_core import BaseGame, OthelloGame, GomokuGame, GoGame, opponent
from .mcts import MCTSSearch, board_to_bits


class AIStrategy(ABC):
    @abstractmethod
    def choose(self, game: BaseGame):
        """返回零基坐标，没有合法位置时返回 None。"""


class RandomAI(AIStrategy):
    def __init__(self, rng=None):
        self.rng = rng or random.Random()

    def choose(self, game):
        moves = game.legal_moves()
        return self.rng.choice(moves) if moves else None


class RuleAI(AIStrategy):
    """黑白棋采用前瞻搜索；其他棋种使用各自的简单规则。"""
    def choose(self, game):
        moves = game.legal_moves()
        if not moves:
            return None
        if isinstance(game, OthelloGame):
            return max(moves, key=lambda move: self._othello_move(game, move))
        if isinstance(game, GomokuGame):
            return max(moves, key=lambda move: self._gomoku_move(game, move))
        return max(moves, key=lambda move: self._go_move(game, move))

    def _score(self, game, color):
        other = opponent(color)
        own = sum(row.count(color) for row in game.board)
        enemy = sum(row.count(other) for row in game.board)
        if game.ended:
            return 100000 if game.winner == color else -100000 if game.winner == other else 0
        n = game.size - 1
        score = 0
        for r, c in ((0, 0), (0, n), (n, 0), (n, n)):
            cell = game.board[r][c]
            if cell == color:
                score += 120
            elif cell == other:
                score -= 120
            else:
                dr, dc = (1 if r == 0 else -1), (1 if c == 0 else -1)
                for nr, nc, cost in ((r+dr, c, 25), (r, c+dc, 25), (r+dr, c+dc, 45)):
                    cell = game.board[nr][nc]
                    score += -cost if cell == color else cost if cell == other else 0
        mobility = len(game.legal_moves(color)) - len(game.legal_moves(other))
        filled = own + enemy
        return score + 12 * mobility + (own-enemy) * (5 if filled > game.size**2 * .78 else 1)

    def _othello_move(self, game, move):
        color = game.current_player
        before, history = game._make_memento(), game._history[:]
        try:
            game.place(*move)
            if game.ended or game.current_player == color:
                return self._score(game, color)
            replies = game.legal_moves()
            scores = []
            after, after_history = game._make_memento(), game._history[:]
            for reply in replies:
                game.place(*reply)
                scores.append(self._score(game, color))
                game._restore(after)
                game._history = after_history[:]
            return min(scores) if scores else self._score(game, color)
        finally:
            game._restore(before)
            game._history = history

    def _gomoku_move(self, game, move):
        r, c = move
        color = game.current_player
        game.board[r][c] = color
        try:
            if game._has_five(r, c, color):
                return 10000
            game.board[r][c] = opponent(color)
            if game._has_five(r, c, opponent(color)):
                return 5000
            neighbors = sum(game.board[i][j] != "."
                            for i in range(max(0,r-1), min(game.size,r+2))
                            for j in range(max(0,c-1), min(game.size,c+2))) - 1
            center = (game.size-1) / 2
            return 10 * neighbors - abs(center-r) - abs(center-c)
        finally:
            game.board[r][c] = "."

    def _go_move(self, game, move):
        before = game._make_memento()
        other = opponent(game.current_player)
        old_count = sum(row.count(other) for row in game.board)
        try:
            game._place_by_rule(*move)
            new_count = sum(row.count(other) for row in game.board)
            _, liberties = game._group_and_liberties(*move)
            return 20 * (old_count-new_count) + len(liberties)
        finally:
            game._restore(before)


class MCTSAI(AIStrategy):
    def __init__(self, iterations=96, seed=2026):
        self.search = MCTSSearch(iterations, seed)

    def choose(self, game):
        if not isinstance(game,OthelloGame) or game.size != 8:
            raise ValueError("三级 AI 支持标准 8×8 黑白棋。")
        move = self.search.choose(*board_to_bits(game))
        if not move:
            return None
        return divmod(move.bit_length()-1,8)


@dataclass
class Player:
    kind: str = "human"
    username: str | None = None

    @property
    def is_ai(self):
        return self.kind != "human"

    @property
    def name(self):
        return {"ai1": "AI 一级", "ai2": "AI 二级", "ai3": "AI 三级（MCTS）"}.get(self.kind, self.username or "游客")

    def choose(self, game, strategies):
        return strategies[self.kind].choose(game)
