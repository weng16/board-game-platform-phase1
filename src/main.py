import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.client import GameClient

def run_demo() -> None:
    with TemporaryDirectory() as directory:
        client = GameClient(Path(directory) / "accounts.json")
        save = str(Path(directory) / "demo.json")
        commands = [
            "start gomoku 8", "place 1 1", "place 2 1", "undo", "resign",
            "start go 8", "place 2 1", "place 2 2", "pass", "pass",
            "register demo_black demo123", "register demo_white demo456",
            "login black demo_black demo123", "login white demo_white demo456",
            "start othello 8", "place 1 1", "place 3 4", "place 3 3",
            "save " + save, "undo", "load " + save, "replay " + save,
            "next", "next", "prev", "exit", "resign",
            "stats demo_black", "stats demo_white", "recordings demo_black",
            "logout black", "logout white", "start othello 8 human ai2",
            "place 3 4", "resign", "start othello 8 ai1 ai2", "auto 2", "auto",
            "start othello 8 ai3 ai2", "auto"
        ]
        print("========== 棋类对战平台第二阶段演示 ==========")
        for command in commands:
            print(f"\n> {command}")
            print(client.execute(command))
        print("\n全部演示完成，程序正常结束。")

if __name__ == "__main__":
    run_demo() if "--demo" in sys.argv else GameClient().run()
