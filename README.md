# 棋类对战平台（第二阶段）

在第一阶段五子棋、围棋代码上新增黑白棋、AI、账号和录像回放。Python 3.10+，仅需标准库。

## 运行

在项目根目录打开终端：

```powershell
py -3 src\main.py
py -3 src\main.py --demo
py -3 tests.py
py -3 tests_phase2.py
```

第一条是交互模式；第二条执行完整固定演示，使用临时账户和录像，不影响日常账号。后两条分别运行第一阶段测试与第二阶段回归测试。PyCharm 可直接运行 src/main.py。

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

角色为 human、ai1、ai2，省略时默认双人。黑白棋棋盘必须为 8 至 18 的偶数，默认推荐 8。系统自动处理被迫弃权；玩家不能主动虚着。人机模式自动执行 AI 回合，AI-AI 模式用 auto 控制。围棋沿用第一阶段的简化数子规则。真人账号在开局前登录，终局后战绩只结算一次；已结算实名局不允许悔棋。录像可独立观察每次落子、虚着、悔棋和认负。

## 模块

- src/game_core.py：BaseGame、公用备忘录、三个棋种、GameFactory 和原平台门面。
- src/session.py：SessionPlatform、Replay，组织对局和持久化。
- src/accounts.py：本地账号仓储及战绩，密码使用带盐 PBKDF2-HMAC-SHA256 摘要。
- src/players.py：统一 Player 角色、AIStrategy、RandomAI 与 RuleAI；黑白棋二级 AI 采用一步对手前瞻和棋盘评分。
- src/client.py、src/console_ui.py、src/main.py：控制台交互、界面建造者、程序入口。
- tests.py / tests_phase2.py：两阶段测试；后者固定 12 局 AI 比赛种子。
- uml/：第二阶段 UML 源码以 phase2_ 开头，report_assets/ 中有对应图片；原有 class_diagram 与 sequence_diagram 文件为第一阶段历史参考。

本地 data/ 账号和 JSON 存档属于运行产生的数据，已通过 .gitignore 排除。视频录好后上传清华云盘，代码和后续 Git 提交应延续第一阶段仓库。MCTS、强化学习与局域网对战属于本次未实现的可选加分功能。
