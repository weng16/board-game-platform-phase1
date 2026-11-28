from pathlib import Path
from game_core import GamePlatform
from console_ui import ConsoleUIBuilder, ConsoleUIDirector, HELP_TEXT


class GameClient:
    def __init__(self) -> None:
        self.platform = GamePlatform(); self.hints_visible = True
        self.ui = ConsoleUIDirector(ConsoleUIBuilder())

    def _show(self) -> str:
        return self.ui.make_game_view(self.platform.game).render() if self.platform.game else "当前没有游戏，请使用 start 开始。"

    def execute(self, command: str) -> str:
        parts = command.strip().split()
        if not parts: return "请输入命令。"
        name, args = parts[0].lower(), parts[1:]
        try:
            if name == "start":
                if len(args) != 2: return "用法：start gomoku|go 大小"
                msg = self.platform.start(args[0].lower(), int(args[1])); return msg + "\n" + self._show()
            if name == "restart":
                if not self.platform.game: return "当前没有游戏，无法重新开始。"
                game = self.platform.game; return self.platform.start(game.game_type, game.size) + "\n" + self._show()
            if name == "help": return HELP_TEXT
            if name == "hints":
                if len(args) != 1 or args[0] not in ("on", "off"): return "用法：hints on|off"
                self.hints_visible = args[0] == "on"; return "操作提示已显示。" if self.hints_visible else "操作提示已隐藏。"
            if name == "quit": return "__QUIT__"
            if not self.platform.game: return "请先使用 start 开始游戏。"
            game = self.platform.game
            if name == "place":
                if len(args) != 2: return "用法：place 行 列"
                msg = game.place(int(args[0])-1, int(args[1])-1); return msg + "\n" + self._show()
            if name == "pass": return game.pass_turn() + "\n" + self._show()
            if name == "undo": return game.undo() + "\n" + self._show()
            if name == "resign": return game.resign() + "\n" + self._show()
            if name == "save":
                if len(args) != 1: return "用法：save 文件名"
                return self.platform.save(args[0])
            if name == "load":
                if len(args) != 1: return "用法：load 文件名"
                return self.platform.load(args[0]) + "\n" + self._show()
            if name == "board": return self._show()
            return "不合法的指令，请输入 help 查看帮助。"
        except ValueError as error:
            return f"输入错误：{error}"

    def run(self) -> None:
        print("欢迎使用棋类对战平台。")
        print(HELP_TEXT)
        while True:
            if self.hints_visible: print("提示：输入 help 可查看所有命令。")
            result = self.execute(input("> "))
            if result == "__QUIT__": print("已退出平台。"); break
            print(result)
