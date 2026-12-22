"""8x8 黑白棋的三级 AI：带启发式先验的蒙特卡洛树搜索。"""
from dataclasses import dataclass, field
from math import log, sqrt, tanh
import random

FULL = (1 << 64) - 1
LEFT = 0x0101010101010101
RIGHT = LEFT << 7
CORNERS = 0x8100000000000081
EDGES = 0xFF818181818181FF


def shift(bits, direction):
    if direction in (1, 9, -7):
        bits &= FULL ^ RIGHT
    elif direction in (-1, 7, -9):
        bits &= FULL ^ LEFT
    return (bits << direction) & FULL if direction > 0 else bits >> -direction


DIRECTIONS = (1, -1, 8, -8, 9, -9, 7, -7)


def bits(mask):
    while mask:
        point = mask & -mask
        yield point
        mask ^= point


def legal(own, other):
    empty = FULL ^ (own | other)
    result = 0
    for d in DIRECTIONS:
        chain = shift(own, d) & other
        for _ in range(5):
            chain |= shift(chain, d) & other
        result |= shift(chain, d) & empty
    return result


def play(own, other, move):
    flipped = 0
    for d in DIRECTIONS:
        point = shift(move, d)
        chain = 0
        while point & other:
            chain |= point
            point = shift(point, d)
        if point & own:
            flipped |= chain
    # 返回以对手为下一行棋方的棋盘。
    return other ^ flipped, own | move | flipped


def evaluate(own, other):
    moves, replies = legal(own, other).bit_count(), legal(other, own).bit_count()
    delta = own.bit_count() - other.bit_count()
    if not moves and not replies:
        return (10000 + delta if delta > 0 else -10000 + delta if delta < 0 else 0)
    corner = (own & CORNERS).bit_count() - (other & CORNERS).bit_count()
    edge = (own & EDGES).bit_count() - (other & EDGES).bit_count()
    danger = 0
    for c, neighbors in ((0,(1,8,9)),(7,(6,14,15)),(56,(48,49,57)),(63,(54,55,62))):
        if not ((own | other) & (1 << c)):
            for i in neighbors:
                danger += -1 if own & (1<<i) else 1 if other & (1<<i) else 0
    empty = 64 - (own | other).bit_count()
    return 100*corner + 11*(moves-replies) + 6*edge + 21*danger + delta*(5 if empty < 14 else -1)


def negamax(own, other, depth, alpha=-100000, beta=100000):
    moves = legal(own, other)
    if not moves:
        if not legal(other, own):
            return evaluate(own, other)
        return -negamax(other, own, depth, -beta, -alpha)
    if depth <= 0:
        return evaluate(own, other)
    best = -100000
    options = sorted(bits(moves), key=lambda m: bool(m & CORNERS), reverse=True)
    for move in options:
        a,b = play(own, other, move)
        score = -negamax(a,b,depth-1,-beta,-alpha)
        best = max(best,score)
        alpha = max(alpha,score)
        if alpha >= beta:
            break
    return best


@dataclass
class MCTSNode:
    own: int
    other: int
    side: int = 1
    move: int = 0
    prior: float = 0
    visits: int = 0
    value: float = 0
    children: list = field(default_factory=list)
    pending: list = field(default_factory=list)
    terminal: bool = False

    def __post_init__(self):
        self.pending = list(bits(legal(self.own,self.other)))
        if not self.pending:
            if legal(self.other,self.own):
                self.pending = [0]
            else:
                self.terminal = True

    def expand(self, move, prior=0):
        self.pending.remove(move)
        a,b = play(self.own,self.other,move) if move else (self.other,self.own)
        child = MCTSNode(a,b,-self.side,move,prior)
        self.children.append(child)
        return child


class MCTSSearch:
    def __init__(self, iterations=96, seed=2026):
        self.iterations = iterations
        self.rng = random.Random(seed)

    def rollout(self, node):
        own, other, side = node.own,node.other,node.side
        # 蒙特卡洛模拟走到终局；角点优先，其余合法点中抽样。
        while True:
            moves = legal(own,other)
            if not moves:
                if not legal(other,own):
                    delta = own.bit_count()-other.bit_count()
                    return side * (1 if delta>0 else -1 if delta<0 else 0)
                own,other,side = other,own,-side
                continue
            move = self.rng.choice(list(bits((moves & CORNERS) or moves)))
            own,other = play(own,other,move)
            side = -side

    def select(self, node):
        # UCT：胜负均从根棋手视角累计，对手节点取相反方向。
        return max(node.children, key=lambda c:
                   node.side * (c.value/c.visits) + 1.2*sqrt(log(node.visits+1)/c.visits)
                   + 0.8*c.prior/(1+c.visits/12))

    def choose(self, own, other):
        root = MCTSNode(own,other)
        if not root.pending or root.pending == [0]:
            return 0
        empty = 64-(own|other).bit_count()
        # 先验采用有限前瞻评分，残局可直接搜索到终局。
        priors = {}
        for move in root.pending:
            a,b = play(own,other,move)
            depth = min(empty-1, 5 if empty <= 10 else 3)
            priors[move] = tanh(-negamax(a,b,depth)/155)
        for _ in range(max(self.iterations,len(root.pending))):
            node, path = root,[root]
            while not node.terminal:
                if node.pending:
                    move = max(node.pending,key=lambda m: priors[m]) if node is root else self.rng.choice(node.pending)
                    node = node.expand(move,priors[move] if node is root else 0)
                    path.append(node)
                    break
                node = self.select(node)
                path.append(node)
            reward = self.rollout(node)
            # 根先验与实际模拟共同参与估计，降低纯随机模拟的方差。
            if len(path)>1:
                reward = .65*reward + .35*path[1].prior
            for item in path:
                item.visits += 1
                item.value += reward
        return max(root.children,key=lambda c: (c.value/c.visits + .9*c.prior,c.visits)).move


def board_to_bits(game):
    own = other = 0
    for r,row in enumerate(game.board):
        for c,cell in enumerate(row):
            if cell == game.current_player:
                own |= 1 << (r*8+c)
            elif cell != ".":
                other |= 1 << (r*8+c)
    return own,other
