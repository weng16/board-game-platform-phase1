from getpass import getpass
from .game_core import BLACK, WHITE, color_name
from .session import SessionPlatform
from .console_ui import ConsoleUIBuilder, ConsoleUIDirector, HELP_TEXT


class GameClient:
    def __init__(self, account_path="data/accounts.json"):
        self.platform = SessionPlatform(account_path)
        self.hints_visible = True
        self.ui = ConsoleUIDirector(ConsoleUIBuilder())
        self.replay = None

    def _show(self):
        if not self.platform.game:
            return "当前没有游戏，请使用 start 开始。"
        return self.ui.make_game_view(self.platform.game).render() + "\n" + self.platform.player_summary()

    def _show_replay(self):
        game, description = self.replay.view()
        return description + "\n" + self.ui.make_game_view(game).render()

    def _continue_human_ai(self):
        if all(p.is_ai for p in self.platform.players.values()):
            return ""
        return self.platform.auto(self.platform.game.size**2)

    def execute(self, command):
        parts = command.strip().split()
        if not parts:
            return "请输入命令。"
        name, args = parts[0].lower(), parts[1:]
        path = command.strip().partition(" ")[2].strip().strip('"')
        try:
            if name == "quit":
                return "__QUIT__"
            if name == "help":
                return HELP_TEXT
            if self.replay is not None:
                if name == "next":
                    self.replay.step(1)
                elif name == "prev":
                    self.replay.step(-1)
                elif name == "exit":
                    self.replay = None
                    return "已退出回放。\n" + self._show()
                elif name != "board":
                    return "回放模式仅支持 next、prev、board、exit。"
                return self._show_replay()
            if name == "replay":
                self.replay = self.platform.read_replay(path)
                try:
                    return self._show_replay()
                except (ValueError, TypeError, KeyError):
                    self.replay = None
                    raise
            if name == "hints" and args in (["on"],["off"]):
                self.hints_visible = args[0] == "on"
                return "操作提示已显示。" if self.hints_visible else "操作提示已隐藏。"
            if name == "register" and len(args) in (1, 2):
                self.platform.accounts.register(args[0], args[1] if len(args)==2 else getpass("密码："))
                return f"账号 {args[0]} 注册成功。"
            if name in ("login", "logout") and args and args[0] in ("black","white"):
                color = BLACK if args[0]=="black" else WHITE
                if name == "logout" and len(args)==1:
                    self.platform.identify(color)
                    return f"{color_name(color)}已退出账号。"
                if name == "login" and len(args) in (2,3):
                    self.platform.identify(color, args[1], args[2] if len(args)==3 else getpass("密码："))
                    return f"{color_name(color)} {args[1]} 登录成功。"
                return "用法：login black|white 用户名 或 logout black|white"
            if name == "stats" and len(args)==1:
                if args[0] not in self.platform.accounts.data["users"]:
                    return "账号不存在。"
                games, wins = self.platform.accounts.stats(args[0])
                return f"{args[0]}：{games} 场，{wins} 胜。"
            if name == "recordings" and len(args)==1:
                if args[0] not in self.platform.identities.values():
                    return "请先登录该账号。"
                return "\n".join(self.platform.accounts.recordings(args[0])) or "暂无关联录像。"
            if name == "start" and len(args) in (2,4):
                message = self.platform.start(args[0].lower(), int(args[1]), *args[2:])
                extra = self._continue_human_ai()
                return "\n".join(filter(None, (message, extra, self._show())))
            if name == "load" and path:
                return self.platform.load(path) + "\n" + self._show()
            game = self.platform.game
            if not game:
                return "请先使用 start 开始游戏。"
            if name == "restart" and not args:
                message = self.platform.start(game.game_type, game.size,
                                              self.platform.players[BLACK].kind, self.platform.players[WHITE].kind)
                return "\n".join(filter(None, (message, self._continue_human_ai(), self._show())))
            if name == "save" and path:
                return self.platform.save(path)
            if name == "board":
                return self._show()
            if name == "auto" and len(args)<=1:
                count = int(args[0]) if args else game.size**2 * 2
                if not 1 <= count <= 1000:
                    return "自动步数必须在 1–1000 之间。"
                return (self.platform.auto(count) or "当前轮到玩家或对局已结束。") + "\n" + self._show()
            if name in ("place", "pass", "resign", "undo"):
                if name != "undo" and self.platform.players[game.current_player].is_ai:
                    return "当前轮到 AI，请输入 auto 执行。"
                if name == "place" and len(args)==2:
                    message = self.platform.perform("place", int(args[0])-1, int(args[1])-1)
                elif name in ("pass","resign","undo") and not args:
                    message = self.platform.perform("pass_turn" if name=="pass" else name)
                else:
                    return "命令参数错误。"
                more = self._continue_human_ai() if name in ("place","pass") else ""
                return "\n".join(filter(None, (message, more, self._show())))
            return "不合法的指令或参数，请输入 help 查看帮助。"
        except (ValueError, TypeError, KeyError, OSError) as error:
            return f"输入错误：{error}"

    def run(self):
        print("欢迎使用棋类对战平台（第二阶段）。")
        print(HELP_TEXT)
        while True:
            if self.hints_visible:
                print("提示：输入 help 可查看所有命令。")
            try:
                result = self.execute(input("> "))
            except EOFError:
                break
            if result == "__QUIT__":
                print("已退出平台。")
                break
            print(result)
