from pathlib import Path
from tempfile import TemporaryDirectory

from src.game_core import BLACK, EMPTY, GamePlatform


def test_gomoku_win() -> None:
    # 验证五子棋横向五连和终局状态。
    platform = GamePlatform()
    platform.start("gomoku", 8)
    game = platform.game
    assert game is not None
    for column in range(1, 5):
        assert game.place(1, column).startswith("黑方")
        assert game.place(2, column).startswith("白方")
    result = game.place(1, 5)
    assert "连成五子" in result
    assert game.ended is True


def test_go_capture_and_pass() -> None:
    # 验证围棋提子、连续虚着结束。
    platform = GamePlatform()
    platform.start("go", 8)
    game = platform.game
    assert game is not None
    game.place(1, 0)  # 黑：第 2 行第 1 列
    game.place(1, 1)  # 白：第 2 行第 2 列
    game.place(0, 1)  # 黑：第 1 行第 2 列
    game.place(7, 7)  # 白
    game.place(1, 2)  # 黑：第 2 行第 3 列
    game.place(7, 6)  # 白
    result = game.place(2, 1)  # 黑，提掉第 2 行第 2 列的白子
    assert "提走对方 1 枚棋子" in result
    assert game.board[1][1] == EMPTY
    assert "虚着" in game.pass_turn()
    assert "双方连续虚着" in game.pass_turn()
    assert game.ended is True


def test_undo_and_save_load() -> None:
    # 验证悔棋，以及 JSON 存档和读档。
    platform = GamePlatform()
    platform.start("gomoku", 8)
    game = platform.game
    assert game is not None
    game.place(0, 0)
    game.place(1, 1)
    assert "悔棋成功" in game.undo()
    assert game.board[1][1] == EMPTY

    game.place(1, 1)
    with TemporaryDirectory() as directory:
        file_path = Path(directory) / "test_save.json"
        assert "保存" in platform.save(str(file_path))
        game.place(2, 2)
        assert "读取成功" in platform.load(str(file_path))
        loaded = platform.game
        assert loaded is not None
        assert loaded.board[2][2] == EMPTY
        assert loaded.board[0][0] == BLACK


def main() -> None:
    test_gomoku_win()
    test_go_capture_and_pass()
    test_undo_and_save_load()
    print("全部自动化测试通过。")


if __name__ == "__main__":
    main()
