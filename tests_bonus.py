"""加分项实测：三级 AI 比较和真实 TCP 回环双客户端同步。"""
import socket
import threading
import unittest
import os
import queue
import subprocess
import sys
import time

from src.game_core import OthelloGame, BLACK, WHITE
from src.players import MCTSAI, RuleAI
from src.mcts import board_to_bits, legal, bits
from src.network import NetworkMatch, HostServer, JsonChannel


class BonusTests(unittest.TestCase):
    def test_network_cli(self):
        with socket.socket() as reserve:
            reserve.bind(("127.0.0.1",0))
            port=reserve.getsockname()[1]
        children=[]

        def launch(*args):
            proc=subprocess.Popen([sys.executable,"-u","-m","src.network",*args,"--port",str(port)],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                  text=True,encoding="utf-8",env={**os.environ,"PYTHONIOENCODING":"utf-8"})
            children.append(proc)
            output=queue.Queue()
            def read():
                for line in proc.stdout:
                    output.put(line)
            threading.Thread(target=read,daemon=True).start()
            return proc,output

        def wait(output,pattern):
            deadline=time.monotonic()+10
            while time.monotonic()<deadline:
                try:
                    if pattern in output.get(timeout=1):
                        return
                except queue.Empty:
                    continue
            self.fail("客户端未输出："+pattern)

        def send(proc,command):
            proc.stdin.write(command+"\n")
            proc.stdin.flush()

        try:
            a,qa=launch("host","--side","black")
            wait(qa,"等待客户端")
            b,qb=launch("join","--side","white")
            wait(qa,"同步 #0")
            wait(qb,"同步 #0")
            for seq,proc,command in [(1,a,"place 3 4"),(2,b,"place 3 3"),(3,b,"undo")]:
                send(proc,command)
                wait(qa,f"同步 #{seq}")
                wait(qb,f"同步 #{seq}")
            send(b,"quit")
            self.assertEqual(b.wait(timeout=5),0)
            send(a,"quit")
            self.assertEqual(a.wait(timeout=5),0)
            print("两个独立终端进程连接、同步与正常退出均通过。",flush=True)
        finally:
            for proc in children:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
                proc.stdin.close()
                proc.stdout.close()

    def test_network(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1",0))
            listener.listen(1)
            guest_sock=socket.create_connection(listener.getsockname(),timeout=5)
            host_sock,_=listener.accept()
            host_sock.settimeout(5)
            guest,host=JsonChannel(guest_sock),JsonChannel(host_sock)
            match=NetworkMatch("othello",8,BLACK)
            events=[]
            server=HostServer(match,host,events.append)
            worker=threading.Thread(target=server.serve_peer,daemon=True)
            worker.start()
            try:
                host.send(match.packet("开始"))
                self.assertEqual(guest.receive()["state"]["current_player"],BLACK)
                server.dispatch(BLACK,"place 3 4")
                remote=guest.receive()
                self.assertEqual(remote,events[-1])
                self.assertEqual(remote["state"]["board"][3][3],BLACK)
                guest.send({"kind":"command","command":"place 3 3"})
                remote=guest.receive()
                self.assertEqual(remote["state"],match.game.to_dict())
                self.assertEqual(remote["state"]["board"][3][3],WHITE)
                guest.send({"kind":"command","command":"undo"})
                remote=guest.receive()
                self.assertEqual(remote["state"]["board"][3][3],BLACK)
                self.assertEqual(remote["state"]["current_player"],WHITE)
                guest.send({"kind":"command","command":"resign"})
                remote=guest.receive()
                self.assertTrue(remote["state"]["ended"])
                self.assertEqual(remote["state"]["winner"],BLACK)
                server.dispatch(BLACK,"restart")
                self.assertFalse(guest.receive()["state"]["ended"])
                print("TCP 双端同步：落子、翻子、悔棋、认负、重开均通过。",flush=True)
                guest.send({"kind":"quit"})
                worker.join(5)
                self.assertFalse(worker.is_alive())
            finally:
                guest.close()
                host.close()

    def test_mcts(self):
        wins=draws=0
        for seed in range(6):
            strong=BLACK if seed%2==0 else WHITE
            game=OthelloGame(8)
            third,second=MCTSAI(seed=2026+seed),RuleAI()
            while not game.ended:
                own,other=board_to_bits(game)
                # 校验 MCTS 的快速棋盘与实际规则引擎始终具有相同合法点。
                self.assertEqual(set(game.legal_moves()),
                                 {divmod(m.bit_length()-1,8) for m in bits(legal(own,other))})
                strategy=third if game.current_player==strong else second
                move=strategy.choose(game)
                self.assertIn(move,game.legal_moves())
                game.place(*move)
            wins+=game.winner==strong
            draws+=game.winner is None
            print(f"第 {seed+1} 局：三级执{'黑' if strong==BLACK else '白'}，{game.message}",flush=True)
        print(f"三级 AI 对二级 AI：胜 {wins}，平 {draws}，负 {6-wins-draws}。",flush=True)
        self.assertGreaterEqual(wins,5)


if __name__=="__main__":
    unittest.main(verbosity=2)
