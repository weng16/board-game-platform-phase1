from __future__ import annotations
from abc import ABC, abstractmethod
from game_core import BaseGame, BLACK, WHITE, EMPTY, color_name


class ConsoleUI:
    def __init__(self) -> None:
        self.parts: list[str] = []
    def add(self, text: str) -> None:
        self.parts.append(text)
    def render(self) -> str:
        return "\n".join(self.parts)


class UIBuilder(ABC):
    @abstractmethod
    def reset(self) -> None: pass
    @abstractmethod
    def build_title(self, game: BaseGame) -> None: pass
    @abstractmethod
    def build_board(self, game: BaseGame) -> None: pass
    @abstractmethod
    def build_status(self, game: BaseGame) -> None: pass
    @abstractmethod
    def get_result(self) -> ConsoleUI: pass


class ConsoleUIBuilder(UIBuilder):
    def reset(self) -> None: self._ui = ConsoleUI()
    def build_title(self, game: BaseGame) -> None: self._ui.add(f"\n===== {game.game_name} {game.size}x{game.size} =====")
    def build_board(self, game: BaseGame) -> None:
        width = len(str(game.size)); header = " " * (width + 2) + " ".join(f"{i:>{width}}" for i in range(1, game.size + 1)); self._ui.add(header)
        symbols = {EMPTY: ".", BLACK: "●", WHITE: "○"}
        for index, row in enumerate(game.board, 1): self._ui.add(f"{index:>{width}} | " + " ".join(symbols[x] for x in row))
    def build_status(self, game: BaseGame) -> None:
        status = "对局已结束" if game.ended else f"当前行棋：{color_name(game.current_player)}"
        self._ui.add(f"{status}；{game.message}")
    def get_result(self) -> ConsoleUI: return self._ui


class ConsoleUIDirector:
    def __init__(self, builder: UIBuilder) -> None: self.builder = builder
    def make_game_view(self, game: BaseGame) -> ConsoleUI:
        self.builder.reset(); self.builder.build_title(game); self.builder.build_board(game); self.builder.build_status(game); return self.builder.get_result()


HELP_TEXT = """可用命令：
  start gomoku|go 大小     开始游戏，棋盘大小为 8 到 19
  restart                  用当前棋种和大小重新开始
  place 行 列              在指定位置落子（行列从 1 开始）
  pass                     围棋虚着
  undo                     悔棋一步（每局最多 3 次）
  resign                   当前行棋方投子认负
  save 文件名              保存当前局面
  load 文件名              读取存档并覆盖当前局面
  board                    显示棋盘
  hints on|off             显示或隐藏操作提示
  help                     显示帮助
  quit                     退出程序"""
