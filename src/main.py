import sys
from pathlib import Path
from client import GameClient

def run_demo() -> None:
    client = GameClient(); save = Path(__file__).parent / "demo_save.json"
    commands = ["start gomoku 8", "place 1 1", "place 2 1", "place 1 2", "place 2 2", "place 1 3", "place 2 3", "save " + str(save), "place 1 4", "undo", "load " + str(save), "resign", "start go 8", "place 2 1", "place 2 2", "place 1 2", "place 8 8", "place 2 3", "place 8 7", "place 3 2", "pass", "pass"]
    print("========== 棋类对战平台第一阶段演示 ==========")
    for command in commands:
        print(f"\n> {command}"); print(client.execute(command))
    print("\n全部演示完成，程序正常结束。")

if __name__ == "__main__":
    run_demo() if "--demo" in sys.argv else GameClient().run()
