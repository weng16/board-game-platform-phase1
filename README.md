# 棋类对战平台（第二阶段）

在第一阶段五子棋、围棋代码上新增黑白棋、AI、账号和录像回放。Python 3.10+，仅需标准库。

## 运行

在项目根目录打开终端：

```powershell
py -3 src\main.py
py -3 src\main.py --demo
py -3 tests.py
py -3 tests_phase2.py
py -3 tests_bonus.py
```

第一条是交互模式；第二条执行固定演示，使用临时账户和录像。其余三条运行第一阶段、第二阶段及加分项测试。PyCharm 可直接运行 src/main.py。

## 命令

| 命令 | 说明 |
|---|---|
| start gomoku 8 | 人人五子棋 |
| start go 9 | 人人围棋 |
| start othello 8 | 人人黑白棋 |
| start othello 8 human ai2 | 人机黑白棋，黑方玩家、白方二级 AI |
| start othello 8 ai1 ai2 | AI 对 AI |
| auto 1 / auto | AI 走一步 / 自动运行一批 |
| place 3 4 | 第 3 行第 4 列落子 |
| pass / undo / resign / restart | 围棋虚着、悔棋、认负、重开 |
| register alice | 注册；随后隐藏输入密码，至少六位 |
| login black alice | 黑方登录；随后输入密码 |
| logout black | 黑方退出账号（开局前或终局后） |
| stats alice | 查看场次和胜场 |
| save saves/match.json / load saves/match.json | 保存、读取对局及录像；支持第一阶段存档 |
| recordings alice | 登录后查看账号关联录像 |
| replay saves/match.json | 回放：next、prev、board、exit |
| board / hints off / hints on / help / quit | 棋盘、提示、帮助、退出 |

角色为 human、ai1、ai2、ai3，省略时默认双人。黑白棋棋盘必须为 8 至 18 的偶数，三级 AI 使用标准 8×8 棋盘。系统自动处理被迫弃权。人机模式自动执行 AI 回合，AI-AI 模式用 auto 控制。围棋沿用第一阶段的简化数子规则。真人账号在开局前登录，终局后战绩只结算一次；已结算实名局不允许悔棋。录像可独立观察每次落子、虚着、悔棋和认负。

## 模块

- src/game_core.py：BaseGame、公用备忘录、三个棋种、GameFactory 和原平台门面。
- src/session.py：SessionPlatform、Replay，组织对局和持久化。
- src/accounts.py：本地账号仓储及战绩，密码使用带盐 PBKDF2-HMAC-SHA256 摘要。
- src/players.py：统一 Player 角色、AIStrategy、RandomAI、RuleAI 与 MCTSAI；三级 AI 用 src/mcts.py 的位棋盘、UCT 和随机模拟。
- src/network.py：TCP 双客户端对战，主机负责统一执行命令并同步状态。
- src/client.py、src/console_ui.py、src/main.py：控制台交互、界面建造者、程序入口。
- tests.py / tests_phase2.py：两阶段测试；后者固定 12 局 AI 比赛种子。
- uml/：第二阶段 UML 源码以 phase2_ 开头，report_assets/ 中有对应图片；原有 class_diagram 与 sequence_diagram 文件为第一阶段历史参考。

本地 data/ 账号和 JSON 存档属于运行产生的数据，已通过 .gitignore 排除。视频录好后上传清华云盘，代码和后续 Git 提交应延续第一阶段仓库。

## 两项加分功能

三级 AI 用于标准 8×8 黑白棋。进入程序后输入：

```text
start othello 8 ai3 ai2
auto
```

三级 AI 使用带启发式先验的蒙特卡洛树搜索：树节点包含访问次数和累计奖励，UCT 选择分支，扩展合法点，随机模拟至终局，再沿路径回传奖励。使用有限前瞻评分作为先验。

在项目根目录打开两个独立终端，分别执行：

```powershell
py -3 -m src.network host --side black
py -3 -m src.network join --side white
```

主机输入 `place 3 4`，客户端输入 `place 3 3`。双方会看到同一同步编号和棋盘。可继续演示 undo、resign、restart、board、quit。若是两台同网电脑，主机设置 `--bind 0.0.0.0`，客户端设置 `--address 主机局域网IP`。网络模式使用独立双人棋局。

运行 `py -3 tests_bonus.py` 验证 6 局 AI 比赛及真实 TCP 连接下的同步，约需半分钟。
