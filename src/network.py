"""局域网对战：TCP + JSON 行协议，主机统一验证并广播棋局。"""
import argparse
from copy import deepcopy
import json
import socket
from threading import Lock, Thread

from .game_core import BLACK, WHITE, GameFactory, color_name, opponent
from .console_ui import ConsoleUIDirector, ConsoleUIBuilder


class JsonChannel:
    def __init__(self, sock):
        self.sock = sock
        self.buffer = bytearray()
        self.lock = Lock()

    def send(self, packet):
        raw = (json.dumps(packet,ensure_ascii=False)+"\n").encode("utf-8")
        with self.lock:
            self.sock.sendall(raw)

    def receive(self):
        while b"\n" not in self.buffer:
            if len(self.buffer) > 65536:
                raise ValueError("网络消息过长。")
            chunk = self.sock.recv(4096)
            if not chunk:
                return None
            self.buffer.extend(chunk)
        end = self.buffer.index(b"\n")
        if end > 65536:
            raise ValueError("网络消息过长。")
        raw = bytes(self.buffer[:end])
        del self.buffer[:end+1]
        packet = json.loads(raw.decode("utf-8"))
        if not isinstance(packet,dict):
            raise ValueError("网络消息格式错误。")
        return packet

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


class NetworkMatch:
    """服务端棋局；客户端只提交命令，服务端生成唯一的状态。"""
    def __init__(self, game_type, size, host_color):
        self.game_type,self.size,self.host_color = game_type,size,host_color
        self.game = GameFactory.create(game_type,size)
        self.sequence = 0

    def packet(self, message):
        state = deepcopy(self.game.to_dict())
        return {"kind":"state","sequence":self.sequence,"message":message,
                "state":state,"host_color":self.host_color}

    def execute(self, color, command):
        parts = command.strip().split()
        if not parts:
            return self.packet("请输入命令。")
        name,args = parts[0],parts[1:]
        g = self.game
        try:
            if name in ("place","pass","resign") and color != g.current_player:
                return self.packet("现在不是你的行棋回合。")
            if name=="place" and len(args)==2:
                message=g.place(int(args[0])-1,int(args[1])-1)
            elif name=="pass" and not args:
                message=g.pass_turn()
            elif name=="resign" and not args:
                message=g.resign()
            elif name=="undo" and not args:
                message=g.undo()
            elif name=="restart" and not args:
                self.game=GameFactory.create(self.game_type,self.size)
                message="双方棋盘已同步重新开始。"
            elif name=="board" and not args:
                message="当前棋盘。"
            else:
                return self.packet("网络指令：place 行 列、pass、undo、resign、restart、board、quit")
            self.sequence += 1
            return self.packet(f"{color_name(color)}指令 {command}：{message}")
        except (TypeError,ValueError):
            return self.packet("输入错误，请使用正确的行列数字。")


class HostServer:
    def __init__(self, match, channel, display):
        self.match,self.channel,self.display = match,channel,display
        self.lock=Lock()

    def dispatch(self,color,command):
        with self.lock:
            packet=self.match.execute(color,command)
            self.channel.send(packet)
            self.display(packet)

    def serve_peer(self):
        try:
            while True:
                item=self.channel.receive()
                if item is None or item.get("kind")=="quit":
                    break
                command=item.get("command")
                if item.get("kind")=="command" and isinstance(command,str) and len(command)<=256:
                    self.dispatch(opponent(self.match.host_color),command)
        except (OSError,ValueError) as error:
            print(f"网络连接结束：{error}",flush=True)
        finally:
            print("对方已离开。输入 quit 可关闭本端。",flush=True)


def show(packet, side):
    data=packet["state"]
    game=GameFactory.create(data["game_type"],data["size"])
    game.load_dict(data)
    ui=ConsoleUIDirector(ConsoleUIBuilder())
    print(f"\n[同步 #{packet['sequence']}] {packet['message']}")
    print(ui.make_game_view(game).render())
    print(f"本端：{color_name(side)}；另一端：{color_name(opponent(side))}",flush=True)


def host(args):
    color=BLACK if args.side=="black" else WHITE
    match=NetworkMatch(args.game,args.size,color)
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.bind((args.bind,args.port))
        listener.listen(1)
        print(f"等待客户端连接 {args.bind}:{args.port}，本端执{color_name(color)}。",flush=True)
        peer,address=listener.accept()
        channel=JsonChannel(peer)
        try:
            hello=channel.receive()
            expected="black" if color==WHITE else "white"
            if not hello or hello.get("kind")!="hello" or hello.get("side") not in ("auto",expected):
                channel.send({"kind":"error","message":f"主机已选择{color_name(color)}，请选择 {expected} 或 auto。"})
                return
            print(f"客户端已连接：{address[0]}",flush=True)
            packet=match.packet("网络对局已开始，黑方先行。")
            channel.send(packet)
            show(packet,color)
            server=HostServer(match,channel,lambda p: show(p,color))
            worker=Thread(target=server.serve_peer,daemon=True)
            worker.start()
            while True:
                command=input("网络> ").strip()
                if command=="quit":
                    channel.send({"kind":"quit"})
                    break
                server.dispatch(color,command)
        except (EOFError,KeyboardInterrupt,OSError,ValueError) as error:
            print(f"已结束网络对战：{error}")
        finally:
            channel.close()


def join(args):
    with socket.create_connection((args.address,args.port),timeout=15) as peer:
        peer.settimeout(None)
        channel=JsonChannel(peer)
        try:
            channel.send({"kind":"hello","side":args.side})
            first=channel.receive()
            if first is None:
                return
            if first.get("kind")=="error":
                print(first["message"])
                return
            side=opponent(first["host_color"])
            show(first,side)

            def receive():
                try:
                    while True:
                        packet=channel.receive()
                        if packet is None or packet.get("kind")=="quit":
                            break
                        show(packet,side)
                except (OSError,ValueError):
                    pass
                finally:
                    print("主机已离开。输入 quit 可关闭本端。",flush=True)

            Thread(target=receive,daemon=True).start()
            while True:
                command=input("网络> ").strip()
                channel.send({"kind":"quit"} if command=="quit" else {"kind":"command","command":command})
                if command=="quit":
                    break
        except (EOFError,KeyboardInterrupt,OSError,ValueError) as error:
            print(f"已结束网络对战：{error}")
        finally:
            channel.close()


def main():
    parser=argparse.ArgumentParser(description="棋类平台局域网对战")
    sub=parser.add_subparsers(dest="mode",required=True)
    server=sub.add_parser("host")
    server.add_argument("--bind",default="127.0.0.1")
    server.add_argument("--port",type=int,default=8765)
    server.add_argument("--side",choices=["black","white"],default="black")
    server.add_argument("--game",choices=["gomoku","go","othello"],default="othello")
    server.add_argument("--size",type=int,default=8)
    client=sub.add_parser("join")
    client.add_argument("--address",default="127.0.0.1")
    client.add_argument("--port",type=int,default=8765)
    client.add_argument("--side",choices=["auto","black","white"],default="auto")
    args=parser.parse_args()
    try:
        (host if args.mode=="host" else join)(args)
    except (OSError,ValueError) as error:
        print(f"启动网络对战失败：{error}")


if __name__=="__main__":
    main()
