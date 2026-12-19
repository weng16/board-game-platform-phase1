"""第二阶段回归测试及可重复的 AI 对战验证。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest
from src.game_core import BLACK, WHITE, EMPTY, OthelloGame, GamePlatform
from src.players import RandomAI, RuleAI
from src.client import GameClient
from src.session import SessionPlatform
from tests import test_gomoku_win, test_go_capture_and_pass, test_undo_and_save_load


def play_match(seed, strong_color):
    game = OthelloGame(8)
    strong, weak = RuleAI(), RandomAI(random.Random(seed))
    forced = False
    while not game.ended:
        before = game.current_player
        ai = strong if before == strong_color else weak
        move = ai.choose(game)
        assert move in game.legal_moves()
        text = game.place(*move)
        forced |= "自动弃权" in text
    return game.winner, forced


class PhaseTwoTests(unittest.TestCase):
    def test_phase_one(self):
        test_gomoku_win()
        test_go_capture_and_pass()
        test_undo_and_save_load()

    def test_othello(self):
        game = OthelloGame(8)
        self.assertEqual(set(game.legal_moves()), {(2,3),(3,2),(4,5),(5,4)})
        old = game.to_dict()
        self.assertIn("非法", game.place(0,0))
        self.assertEqual(game.board[0][0], EMPTY)
        self.assertIn("翻转 1", game.place(2,3))
        self.assertEqual(game.board[3][3], BLACK)
        self.assertEqual(game.current_player, WHITE)
        self.assertIn("悔棋成功", game.undo())
        self.assertEqual(game.to_dict()["board"], old["board"])
        # 一步将填满棋盘；另一种边界下双方都没有合法棋步。
        game.board = [[BLACK]*8 for _ in range(8)]
        game.board[0][0], game.board[0][1] = EMPTY, WHITE
        self.assertIn("棋盘已满", game.place(0,0))
        self.assertEqual(game.winner, BLACK)
        game = OthelloGame(8)
        game.board = [[BLACK]*8 for _ in range(8)]
        game.board[0][0], game.board[0][1], game.board[7][7] = EMPTY, WHITE, EMPTY
        self.assertIn("双方都无合法棋步", game.place(0,0))

    def test_accounts_replay_and_compatibility(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            client = GameClient(root/"accounts.json")
            for command in ("register alice sample123","register bob sample456",
                            "login black alice sample123","login white bob sample456"):
                self.assertIn("成功", client.execute(command))
            self.assertIn("alice", client.execute("start othello 8"))
            self.assertIn("翻转", client.execute("place 3 4"))
            save = root/"record.json"
            self.assertIn("保存",client.execute(f"save {save}"))
            self.assertIn("录像 0/1",client.execute(f"replay {save}"))
            self.assertIn("录像 1/1",client.execute("next"))
            self.assertIn("录像 0/1",client.execute("prev"))
            client.execute("exit")
            self.assertIn("认负",client.execute("resign"))
            self.assertIn("1 场，1 胜",client.execute("stats alice"))
            self.assertIn("1 场，0 胜",client.execute("stats bob"))
            self.assertIn("record.json",client.execute("recordings alice"))
            self.assertIn("读取成功",client.execute(f"load {save}"))
            client.execute("resign")
            self.assertIn("1 场，1 胜",client.execute("stats alice"))
            reopened = SessionPlatform(root/"accounts.json")
            self.assertEqual(reopened.accounts.stats("alice"), (1,1))
            self.assertNotIn("sample123",(root/"accounts.json").read_text(encoding="utf-8"))

    def test_ai_modes(self):
        with TemporaryDirectory() as directory:
            client = GameClient(Path(directory)/"a.json")
            client.execute("start othello 8 human ai2")
            self.assertIn("AI 二级",client.execute("place 3 4"))
            client.execute("start othello 8 ai1 ai2")
            self.assertIn("AI 一级",client.execute("auto 1"))
            client.execute("auto")
            self.assertTrue(client.platform.game.ended)

    def test_legacy_save_and_undo_history(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            original = GamePlatform()
            original.start("gomoku", 8)
            original.game.place(0,0)
            original.save(str(path/"old.json"))
            session = SessionPlatform(path/"accounts.json")
            self.assertIn("读取成功", session.load(path/"old.json"))
            self.assertEqual(session.game.board[0][0], BLACK)
            session.perform("place", 1,1)
            session.save(path/"new.json")
            self.assertIn("读取成功",session.load(path/"new.json"))
            self.assertIn("悔棋成功",session.perform("undo"))
            self.assertEqual(session.game.board[1][1], EMPTY)

    def test_ai_strength(self):
        wins = draws = skips = 0
        for seed in range(12):
            color = BLACK if seed % 2 == 0 else WHITE
            winner, forced = play_match(seed, color)
            wins += winner == color
            draws += winner is None
            skips += forced
        print(f"\nAI 二级对一级（交替执黑白，固定种子 0–11）：胜 {wins}，平 {draws}，负 {12-wins-draws}；自动弃权出现 {skips} 局。")
        self.assertGreaterEqual(wins, 9)
        self.assertGreater(skips, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
